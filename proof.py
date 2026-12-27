"""Compare observed, synthetic-friendly system outputs against explicit case contracts."""
import argparse
import hashlib
import json
from pathlib import Path

def canonical(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))

def read(path):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj: raise ValueError(f"Duplicate JSON key: {k}")
            obj[k]=v
        return obj
    raw=Path(path).read_bytes()
    obj=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda s: (_ for _ in ()).throw(ValueError("Invalid JSON constant")))
    return obj,hashlib.sha256(raw).hexdigest()

def index(observations,key_fields,compare_fields):
    idx={}
    for row in observations:
        if not isinstance(row,dict) or not all(k in row for k in key_fields+compare_fields):
            raise ValueError("Missing key or comparison field")
        if any(row[k] is None or isinstance(row[k],(dict,list)) for k in key_fields):
            raise ValueError("Key must be nonnull scalar")
        key=canonical([row[k] for k in key_fields])
        if key in idx: raise ValueError("Duplicate output key")
        idx[key]=row
    return idx

def observations(result,case):
    if not isinstance(result,dict):raise ValueError("Missing observation")
    for k in ("input_id","baseline_id","revision","run_id"):
        if not isinstance(result.get(k),str) or not result[k].strip():
            raise ValueError("Missing evidence identifier: "+k)
    if result["input_id"]!=case["input_id"] or result["baseline_id"]!=case["baseline_id"]:
        raise ValueError("Different input or starting-state ID")
    if result.get("status")!="observed" or not isinstance(result.get("rows"),list):
        raise ValueError("No observed output")
    return result["rows"]

def compare(case,reference,target):
    result={"case_id":case["case_id"],"status":"not_comparable","differences":[]}
    try:
        keys,fields=case["key_fields"],case["compare_fields"]
        if not keys or not fields or len(set(keys+fields))!=len(keys+fields) or not all(isinstance(k,str) and k for k in keys+fields):
            raise ValueError("Invalid case fields")
        ref=observations(reference,case)
        tgt=observations(target,case)
        result.update(reference_rows=len(ref),target_rows=len(tgt),reference_run=reference["run_id"],target_run=target["run_id"],reference_revision=reference["revision"],target_revision=target["revision"])
        ri=index(ref,keys,fields); ti=index(tgt,keys,fields)
        if not ri and not ti:
            if case.get("expect_empty") is True:
                result["status"]="match";result["reason"]="Both observations explicitly empty; case expects no output"
            else:result["reason"]="Both empty but case has no explicit no-output expectation"
            return result
        d=result["differences"]
        if not ri and case.get("expect_empty") is not True:
            result["reason"]="Reference has no rows for a positive-output case"
            return result
        if case.get("expect_empty") is True and ri:
            result["reason"]="Reference contradicts explicit no-output contract"
            return result
        for k in sorted(set(ri)|set(ti)):
            if k not in ri:d.append({"key":json.loads(k),"type":"unexpected_key"})
            elif k not in ti:d.append({"key":json.loads(k),"type":"missing_key"})
            else:
                for f in fields:
                    if canonical(ri[k][f])!=canonical(ti[k][f]):
                        # Do not embed business values in the result; use local data for drilldown.
                        d.append({"key":json.loads(k),"type":"field_mismatch","field":f})
        result["status"]="mismatch" if d else "match"
        return result
    except (ValueError,KeyError,TypeError) as e:
        result["reason"]=str(e)
        return result

def run(contract,ref,tgt):
    if not isinstance(contract,list) or not contract or not isinstance(ref,dict) or not isinstance(tgt,dict):
        raise ValueError("Expected nonempty case list and observation maps")
    ids=[c["case_id"] for c in contract]
    if any(not isinstance(x,str) or not x for x in ids) or len(set(ids))!=len(ids):
        raise ValueError("Duplicate/invalid case IDs")
    if (set(ref)|set(tgt))-set(ids):
        raise ValueError("Observation IDs absent from contract")
    results=[compare(c,ref.get(c["case_id"]),tgt.get(c["case_id"])) for c in contract]
    counts={s:sum(r["status"]==s for r in results) for s in ("match","mismatch","not_comparable")}
    comparable=counts["match"]+counts["mismatch"]
    return {"counts":counts,"total_cases":len(results),"comparable_cases":comparable,"all_cases_pass":counts["match"]==len(results),"results":results}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("contract");p.add_argument("reference");p.add_argument("target");p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        c,ch=read(a.contract);r,rh=read(a.reference);t,th=read(a.target)
        report=run(c,r,t)
        report["input_file_sha256"]={"contract":ch,"reference":rh,"target":th}
        report["scope_note"]="File comparison only: supplied evidence claims are not independently authenticated."
        with a.output.open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2);f.write("\n")
    except (ValueError,OSError,TypeError,KeyError) as ex:p.exit(2,f"Error: {ex}\n")
    return 0 if report["all_cases_pass"] else 1

if __name__=="__main__":raise SystemExit(main())
