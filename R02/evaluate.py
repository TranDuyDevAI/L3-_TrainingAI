"""Development benchmark: retrieval and generation scored independently."""
import argparse
import json
from pathlib import Path
from R01.pipeline import Index, answer, NOT_FOUND

HERE=Path(__file__).resolve().parent


def evaluate(cases=None,index=None,generator=None):
    cases=cases or json.loads((HERE/"cases.json").read_text(encoding="utf8"))
    index=index or Index()
    sources={c.id:c for c in index.chunks}
    rows=[]
    for case in cases:
        result=answer(case["question"],index,generator)
        gold=set(case["gold"]); ranked=result["retrieved"]
        claims=result["claims"]
        # Each label is authored from source lines, not derived from results.
        support=[c["id"] in ranked and c["id"] in sources and c["quote"] in sources[c["id"]].text for c in claims]
        citation=[ok and c["source"]==sources[c["id"]].citation and c["sha256"]==sources[c["id"]].sha256
                  for ok,c in zip(support,claims)]
        retrieved=set(ranked)
        expected=all(fragment.casefold() in result["answer"].casefold() for fragment in case["must"])
        relevant=bool(gold) and not result["abstained"] and expected and any(c["id"] in gold for c in claims)
        rows.append({"id":case["id"],"question":case["question"],"gold":case["gold"],
                    "ranked":ranked,"recall_at_3":len(gold&retrieved)/len(gold) if gold else None,
                    "precision_at_3":len(gold&retrieved)/3 if gold else None,
                    "mrr":next((1/(j+1) for j,i in enumerate(ranked) if i in gold),0) if gold else None,
                    "faithful_claims":sum(support),"claims":len(claims),"correct_citations":sum(citation),
                    "answer_relevant":relevant if gold else None,
                    "correct_abstain":result["abstained"] and result["answer"]==NOT_FOUND if not gold else None,
                    "result":result})
    positives=[r for r in rows if r["gold"]]; negatives=[r for r in rows if not r["gold"]]
    total=sum(r["claims"] for r in rows)
    summary={"cases":len(rows),"answerable":len(positives),"unanswerable":len(negatives),
             **{k:sum(r[k] for r in positives)/len(positives) if positives else None for k in ("recall_at_3","precision_at_3","mrr")},
             "groundedness":sum(r["faithful_claims"] for r in rows)/total if total else None,
             "citation_accuracy":sum(r["correct_citations"] for r in rows)/total if total else None,
             "answer_relevance":sum(r["answer_relevant"] for r in positives)/len(positives) if positives else None,
             "abstention_unanswerable":sum(r["correct_abstain"] for r in negatives)/len(negatives) if negatives else None,
             "unsupported_claims":total-sum(r["faithful_claims"] for r in rows),
             "backend":"generator" if generator else "extractive_baseline"}
    return {"summary":summary,"rows":rows}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path)
    parser.add_argument("--cases",type=Path,default=HERE/"cases.json")
    parser.add_argument("--ollama",action="store_true")
    args=parser.parse_args()
    generator=None
    if args.ollama:
        from H01.model import Ollama
        model=Ollama()
        generator=lambda messages,schema:model.complete(messages,schema,20,512)["proposal"]
        if not args.output: parser.error("Live run requires an explicit output path; do not overwrite reference evidence")
    result=evaluate(json.loads(args.cases.read_text(encoding="utf8")),generator=generator)
    output=args.output or HERE/"results.json"
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result["summary"],ensure_ascii=False,indent=2))
