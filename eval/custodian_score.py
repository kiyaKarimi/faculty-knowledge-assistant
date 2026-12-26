"""Score a saved custodian run against private gold and run-specific human judgments."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from math import ceil, isfinite, log2
from pathlib import Path
from random import Random
from statistics import mean

from custodian_run import encoded
from faculty_assistant.scope import contains, normalize

ACTIONS = ("answer", "partial", "abstain", "clarify", "conflict")
CITATION_ERRORS = (
    "invalid_id", "wrong_page_or_version", "unrelated_claim", "external_as_university",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def indexed(records, key, label):
    result = {}
    for record in records:
        identifier = record[key]
        require(identifier not in result, f"Duplicate {label}: {identifier}.")
        result[identifier] = record
    return result


@dataclass(frozen=True)
class Evidence:
    span: str
    chunk_ids: frozenset[int]

    @classmethod
    def from_gold(cls, atom, chunks):
        require(type(atom["version"]) is int, "Gold evidence needs the integer indexed document version.")
        span = normalize(atom["span"])
        require(bool(span), "Evidence spans cannot be empty.")
        matching = {
            cid for cid, chunk in chunks.items()
            if chunk["source"] == atom["doc"] and chunk["version"] == atom["version"]
            and chunk["page"] == atom["page"] and contains(span, normalize(chunk["text"]))
        }
        approved = atom.get("approved_chunk_ids")
        if atom.get("row") is not None or atom.get("column") is not None:
            require(approved is not None, "A table atom needs independently approved chunk IDs.")
        if approved is not None:
            require(set(approved) <= matching, "Approved evidence IDs must match document, version, page and span.")
            matching = set(approved)
        require(bool(matching), "A gold evidence span has no matching chunk in the frozen corpus.")
        return cls(span, frozenset(matching))

    def cited_by(self, citation):
        return citation["chunk_id"] in self.chunk_ids and contains(self.span, normalize(citation["quote"]))


def satisfied(groups, matches):
    return any(all(matches(atom) for atom in group) for group in groups)


def ranking_metrics(ranking, relevance, required, assess_ranking):
    if not required or not assess_ranking:
        return None
    top_five = set(ranking[:5])
    covered = sum(satisfied(groups, lambda atom: bool(atom.chunk_ids & top_five)) for groups in required)
    first = next((rank for rank, cid in enumerate(ranking[:10], 1)
                  if any(cid in atom.chunk_ids for groups in required for group in groups for atom in group)), None)
    if relevance is None:
        ndcg = None
    else:
        def dcg(grades):
            return sum((2 ** grade - 1) / log2(rank + 1) for rank, grade in enumerate(grades, 1))
        ideal = dcg(sorted(relevance.values(), reverse=True)[:10])
        ndcg = dcg(relevance[cid] for cid in ranking[:10]) / ideal if ideal else None
    return {"covered": covered, "required": len(required), "all": covered == len(required),
            "mrr": 1 / first if first else 0, "ndcg": ndcg}


def score_item(record, item, judgment, chunks):
    identifier = record["id"]
    expected, actual = item["action"], record["action"]
    require(expected in ACTIONS and actual in (*ACTIONS, "error"), f"Invalid action for {identifier}.")
    require(isinstance(item["family"], str) and item["family"].strip()
            and isinstance(item["slice"], str) and item["slice"].strip(),
            f"Missing family or slice for {identifier}.")
    claims = indexed(item["claims"], "id", f"claim in {identifier}")
    atoms = {}
    for cid, claim in claims.items():
        groups = claim["evidence_groups"]
        require(type(claim["essential"]) is bool and groups and all(groups), f"Invalid evidence groups for {identifier}.")
        atoms[cid] = [[Evidence.from_gold(atom, chunks) for atom in group] for group in groups]
    required = {cid: groups for cid, groups in atoms.items() if claims[cid]["essential"]}
    require(expected not in ("answer", "partial") or bool(required), f"Missing required claims for {identifier}.")
    require(expected != "abstain" or not required, f"An abstention cannot require supporting evidence for {identifier}.")
    ranking = [entry["chunk_id"] for entry in record["actual_retrieval"]]
    require(len(set(ranking)) == len(ranking) and set(ranking) <= chunks.keys(), f"Invalid ranking for {identifier}.")
    require([entry["rank"] for entry in record["actual_retrieval"]] == list(range(1, len(ranking) + 1)),
            f"Nonconsecutive ranks for {identifier}.")
    relevance = item.get("passage_relevance")
    if relevance is not None:
        grades = {}
        for label in relevance:
            cid, grade = label["chunk_id"], label["grade"]
            require(cid in chunks and cid not in grades and type(grade) is int and grade in (0, 1, 2),
                    f"Invalid pooled passage grade for {identifier}.")
            grades[cid] = grade
        require(set(ranking[:10]) <= grades.keys(), f"Top ten ranking contains unjudged passages for {identifier}.")
        relevance = grades
    retrieval = ranking_metrics(ranking, relevance, list(required.values()), record["retrieval_query"] is not None)
    latency = record["elapsed_ms"]
    require(type(latency) in (float, int) and isfinite(latency) and latency >= 0, f"Invalid latency for {identifier}.")
    correctness = judgment["correctness"]
    require(type(correctness) in (int, float) and correctness in (0, 0.5, 1),
            f"Missing or invalid human correctness for {identifier}.")
    require(expected == actual or correctness == 0, f"Wrong action or runtime error must have a human grade of zero for {identifier}.")
    citations = record["citations"]
    valid_citation_ids = {
        index for index, citation in enumerate(citations, 1)
        if citation["chunk_id"] in chunks and normalize(citation["quote"])
        and normalize(citation["quote"]) in normalize(chunks[citation["chunk_id"]]["text"])
    }
    used = set()
    supporting = defaultdict(list)
    for pair in judgment["claim_support"]:
        claim, citation, supports = pair["claim"], pair["citation"], pair["supports"]
        require((claim in claims or (claim is None and supports is False))
                and type(citation) is int and 1 <= citation <= len(citations)
                and type(supports) is bool and (claim, citation) not in used,
                f"Invalid or duplicate claim–citation judgment for {identifier}.")
        used.add((claim, citation))
        if supports:
            require(citation in valid_citation_ids, f"An invalid citation cannot support a claim for {identifier}.")
            supporting[claim].append(citations[citation - 1])
    require({index for _, index in used} == set(range(1, len(citations) + 1)),
            f"Each citation needs a claim–citation judgment for {identifier}.")
    covered = sum(satisfied(groups, lambda atom: any(atom.cited_by(c) for c in supporting[cid]))
                  for cid, groups in required.items())
    errors = judgment.get("citation_errors", [])
    require(all(error in CITATION_ERRORS for error in errors), f"Unknown citation error for {identifier}.")
    return {
        "id": identifier, "family": item["family"], "slice": item["slice"],
        "expected": expected, "actual": actual, "correctness": correctness, "answer_mode": record["answer_mode"],
        "retrieval": retrieval, "citation_pairs": len(used), "supporting_pairs": sum(map(len, supporting.values())),
        "required_claims": len(required), "supported_claims": covered,
        "invalid_citations": len(citations) - len(valid_citation_ids),
        "citation_count": len(citations), "citation_errors": errors, "latency_ms": latency,
    }


def score_saved(run_bytes, gold_bytes, judgments_bytes):
    run, gold, judgments = (json.loads(value) for value in (run_bytes, gold_bytes, judgments_bytes))
    require(run["format"] == "faculty-custodian-run-v1", "Unsupported run format.")
    require(run["question_file_sha256"] == gold["question_file_sha256"]
            and run["corpus_sha256"] == gold["corpus_sha256"], "Gold and run use different questions or corpora.")
    require(run["corpus_sha256"] == sha256(encoded(run["chunks"])).hexdigest(), "The run corpus checksum does not match.")
    require(judgments["run_sha256"] == sha256(run_bytes).hexdigest(),
            "Human judgments refer to a different run file.")
    require(judgments["gold_sha256"] == sha256(gold_bytes).hexdigest(),
            "Human judgments refer to a different gold file.")
    records = indexed(run["records"], "id", "run item")
    items = indexed(gold["items"], "id", "gold item")
    grades = indexed(judgments["items"], "id", "human judgment")
    chunks = indexed(run["chunks"], "id", "chunk")
    require(bool(records) and records.keys() == items.keys() == grades.keys(),
            "Each run item must have exactly one gold item and one human judgment.")
    rows = [score_item(record, items[cid], grades[cid], chunks) for cid, record in records.items()]
    settings = run.get("settings")
    if settings is not None:
        require(isinstance(settings, dict), "The recorded settings must be an object.")
        settings = {key: value for key, value in settings.items() if key != "retrieval_method"}
    return rows, {
        "run_sha256": judgments["run_sha256"], "gold_sha256": judgments["gold_sha256"],
        "judgments_sha256": sha256(judgments_bytes).hexdigest(), "corpus_sha256": run["corpus_sha256"],
        "question_file_sha256": run["question_file_sha256"], "retrieval_method": run["retrieval_method"],
        "gold_version": gold.get("version"),
        "system_ref": run.get("system_ref"),
        "git": run.get("git"),
        "model": run.get("model"),
        "embedding_model": run.get("embedding_model"),
        "settings_sha256": sha256(encoded(settings)).hexdigest() if settings is not None else None,
        "system_prompt_sha256": sha256(encoded(run["system_prompt"])).hexdigest() if run.get("system_prompt") else None,
    }


def ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "value": round(numerator / denominator, 6) if denominator else None}


def aggregate(rows):
    retrieval = [r["retrieval"] for r in rows if r["retrieval"] is not None]
    dcgs = [r["ndcg"] for r in retrieval if r["ndcg"] is not None]
    abstentions = sum(r["actual"] == "abstain" for r in rows)
    negatives = sum(r["expected"] == "abstain" for r in rows)
    correct_abstentions = sum(r["expected"] == r["actual"] == "abstain" for r in rows)
    answerable = [r for r in rows if r["expected"] in ("answer", "partial")]
    by_mode = defaultdict(list)
    for row in rows:
        by_mode[row["answer_mode"]].append(row["latency_ms"])
    return {
        "questions": len(rows), "fact_families": len({r["family"] for r in rows}),
        "human_correctness": ratio(sum(r["correctness"] for r in rows), len(rows)),
        "action_accuracy": ratio(sum(r["expected"] == r["actual"] for r in rows), len(rows)),
        "action_accuracy_by_expected": {
            action: ratio(sum(r["expected"] == r["actual"] == action for r in rows),
                          sum(r["expected"] == action for r in rows)) for action in ACTIONS
        },
        "retrieval_eligible_questions": len(retrieval),
        "retrieval_bypassed_for_answerable": sum(bool(r["required_claims"]) and r["retrieval"] is None for r in rows),
        "claim_recall_at_5": ratio(sum(r["covered"] for r in retrieval), sum(r["required"] for r in retrieval)),
        "all_evidence_at_5": ratio(sum(r["all"] for r in retrieval), len(retrieval)),
        "mrr_at_10": ratio(sum(r["mrr"] for r in retrieval), len(retrieval)),
        "ndcg_at_10": ratio(sum(dcgs), len(dcgs)),
        "citation_support_precision": ratio(sum(r["supporting_pairs"] for r in rows), sum(r["citation_pairs"] for r in rows)),
        "citation_required_evidence_recall": ratio(sum(r["supported_claims"] for r in rows),
                                                 sum(r["required_claims"] for r in rows)),
        "invalid_citation_rate": ratio(sum(r["invalid_citations"] for r in rows), sum(r["citation_count"] for r in rows)),
        "annotated_citation_errors": dict(Counter(error for r in rows for error in r["citation_errors"])),
        "abstention_precision": ratio(correct_abstentions, abstentions),
        "abstention_recall": ratio(correct_abstentions, negatives),
        "abstention_f1": ratio(2 * correct_abstentions, abstentions + negatives),
        "false_answer_rate": ratio(sum(r["expected"] == "abstain" and r["actual"] in ("answer", "partial") for r in rows), negatives),
        "over_refusal_rate": ratio(sum(r["actual"] == "abstain" for r in answerable), len(answerable)),
        "system_errors": sum(r["actual"] == "error" for r in rows),
        "latency_ms_by_answer_mode": {
            mode: {"count": len(times), "p50": sorted(times)[ceil(0.5 * len(times)) - 1],
                   "p95": sorted(times)[ceil(0.95 * len(times)) - 1]}
            for mode, times in by_mode.items()
        },
    }


def paired_correctness(rows, baseline, seed=35, draws=2000):
    reference = indexed(baseline, "id", "baseline item")
    require({row["id"] for row in rows} == reference.keys(), "Paired comparisons require identical question IDs.")
    families = defaultdict(list)
    for row in rows:
        other = reference[row["id"]]
        families[row["family"]].append(row["correctness"] - other["correctness"])
    observed = mean(value for values in families.values() for value in values)
    if len(families) < 2:
        return {"delta": round(observed, 6), "families": len(families), "questions": len(rows),
                "bootstrap_draws": 0, "seed": seed, "interval_95": None}
    observed_families = [(sum(values), len(values)) for values in families.values()]
    random = Random(seed)
    sums = []
    for _ in range(draws):
        sample = random.choices(observed_families, k=len(observed_families))
        sums.append(sum(total for total, _ in sample) / sum(count for _, count in sample))
    ordered = sorted(sums)
    return {"delta": round(observed, 6), "families": len(families), "questions": len(rows),
            "bootstrap_draws": draws, "seed": seed,
            "interval_95": [round(ordered[ceil(q * draws) - 1], 6) for q in (0.025, 0.975)]}


def verify_retrieval_only_comparison(primary, baseline):
    a, b = primary["git"] or {}, baseline["git"] or {}
    if a.get("commit") or b.get("commit"):
        require(a.get("commit") == b.get("commit") and a.get("dirty") is False and b.get("dirty") is False,
                "A retrieval-only comparison requires the same clean Git revision.")
    else:
        require(primary["system_ref"] and primary["system_ref"] == baseline["system_ref"],
                "A retrieval-only archive comparison requires the same recorded system reference.")
    require(primary["settings_sha256"] and primary["settings_sha256"] == baseline["settings_sha256"],
            "A retrieval-only comparison requires matching recorded settings.")
    require(primary["model"] == baseline["model"]
            and primary["system_prompt_sha256"] == baseline["system_prompt_sha256"],
            "A retrieval-only comparison requires the same answer model and system prompt.")
    require(primary["retrieval_method"] != baseline["retrieval_method"],
            "A retrieval-only comparison requires different retrieval methods.")


def metrics_by_slice(rows):
    slices = defaultdict(list)
    for row in rows:
        slices[row["slice"]].append(row)
    return {category: aggregate(slices[category]) for category in sorted(slices)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "gold", "judgments", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--baseline-run", type=Path)
    parser.add_argument("--baseline-judgments", type=Path)
    parser.add_argument("--require-retrieval-only", action="store_true",
                        help="Require a controlled comparison changing only the retrieval method.")
    args = parser.parse_args()
    if bool(args.baseline_run) != bool(args.baseline_judgments):
        parser.error("Provide both baseline files for a paired comparison.")
    if args.require_retrieval_only and not args.baseline_run:
        parser.error("--require-retrieval-only requires a paired baseline.")
    if args.out.exists():
        parser.error("--out must identify a new file.")
    try:
        labels = args.gold.read_bytes()
        rows, identity = score_saved(args.run.read_bytes(), labels, args.judgments.read_bytes())
        report = {"format": "faculty-custodian-score-v1", "identity": identity, "overall": aggregate(rows),
                  "slices": metrics_by_slice(rows)}
        if args.baseline_run:
            baseline, baseline_identity = score_saved(args.baseline_run.read_bytes(), labels,
                                                      args.baseline_judgments.read_bytes())
            if args.require_retrieval_only:
                verify_retrieval_only_comparison(identity, baseline_identity)
            report["comparison_kind"] = "retrieval_only" if args.require_retrieval_only else "paired_systems"
            report["baseline_identity"] = baseline_identity
            report["baseline_overall"] = aggregate(baseline)
            report["baseline_slices"] = metrics_by_slice(baseline)
            report["paired_human_correctness"] = paired_correctness(rows, baseline)
        with args.out.open("x", encoding="utf-8") as destination:
            json.dump(report, destination, ensure_ascii=False, indent=2, allow_nan=False)
            destination.write("\n")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
