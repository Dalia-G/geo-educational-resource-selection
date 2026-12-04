"""Reclassify empty-body HTTP 403 records (credential-proxy session expiry) as proxy_denied; they are not API attempts."""
import json, glob, os, sys
n = 0
for f in glob.glob(os.path.join(sys.argv[1], "*__attempt_*.json")):
    x = json.load(open(f))
    if x.get("status") == "fatal_error" and x.get("http_status") == 403 and not (x.get("body") or "").strip():
        rid = x["request_id"]; d = os.path.dirname(f)
        k = len(glob.glob(os.path.join(d, rid + "__proxy_denied_*.json"))) + 1
        x["status"] = "proxy_session_expired"; x["original_file"] = os.path.basename(f)
        json.dump(x, open(os.path.join(d, f"{rid}__proxy_denied_{k}.json"), "w"), indent=1); os.remove(f); n += 1
print("reclassified", n)
