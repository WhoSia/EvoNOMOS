"""Interface insertion natural experiment (protocol.txt, sealed 90b7034).

Usage: python3 -I run.py REPO_DIR [REPO_DIR ...] > result.json
Standard library only; module, import, interface and signature parsing reused from K1.
"""
import importlib.util
import json
import pathlib
import random
import subprocess
import sys
import time

sys.dont_write_bytecode = True
_K1 = pathlib.Path(__file__).resolve().parents[3] / "research/duet_paper_hunt_20261230/k1_comodify.py"
_spec = importlib.util.spec_from_file_location("k1_comodify", _K1)
K1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K1)

W = 40
MIN_SPEC = 3
MIN_COHORT = 5
SEED = 20261231
BOOT = 2000
ZERO = "0" * 40


def history(repo):
    """First-parent, no-merge commits oldest first: (sha, parent, {path: (status, old_blob, new_blob)})."""
    out = subprocess.run(["git", "-C", repo, "log", "--first-parent", "--no-merges", "--reverse",
                          "--no-renames", "--raw", "--no-abbrev", "--format=@%H %P", "HEAD"],
                         check=True, capture_output=True, text=True, errors="replace").stdout
    commits, cur = [], None
    for line in out.splitlines():
        if line.startswith("@"):
            parts = line[1:].split()
            cur = (parts[0], parts[1] if len(parts) > 1 else None, {})
            commits.append(cur)
        elif line.startswith(":") and cur is not None:
            meta, path = line.split("\t", 1)
            f = meta.split()
            cur[2][path] = (f[4], f[2], f[3])
    return [c for c in commits if c[1]]


def class_shape(inf):
    return None if inf is None else (frozenset((n, tuple(b)) for n, b in inf["classes"]), frozenset(inf["ifaces"]))


def is_candidate(blobs, changes):
    for path, (st, old, new) in changes.items():
        if not path.endswith(".py") or K1.is_test(path) or new == ZERO:
            continue
        a = class_shape(blobs.info(old)) if old != ZERO else None
        b = class_shape(blobs.info(new))
        if b is not None and a != b:
            return True
    return False


def interventions(repo, blobs, hist):
    found = []
    for idx, (c, p, changes) in enumerate(hist):
        if not is_candidate(blobs, changes):
            continue
        info_p, imp_p, impl_p = K1.snapshot(repo, blobs, p)
        info_c, _, impl_c = K1.snapshot(repo, blobs, c)
        for P, ifs in sorted(impl_c.items()):
            if K1.is_test(P) or impl_p.get(P) or info_p.get(P) is None:
                continue
            ifs = sorted(i for i in ifs if i != P)
            if not ifs:
                continue
            K = sorted(x for x in imp_p.get(P, set()) if not K1.is_test(x) and x not in ifs)
            if not K:
                continue
            ctrl = sorted(x for x in info_p if not K1.is_test(x) and x != P and x not in K and x not in ifs)
            found.append({"commit": c, "index": idx, "provider": P, "interfaces": ifs, "clients": K,
                          "control": ctrl})
    return found


def window_events(blobs, hist, iv, after):
    P, K, ifs, ctrl = iv["provider"], set(iv["clients"]), set(iv["interfaces"]), set(iv["control"])
    rng = range(iv["index"] + 1, len(hist)) if after else range(iv["index"] - 1, -1, -1)
    ev = []
    for j in rng:
        c, _, ch = hist[j]
        if P not in ch or ch[P][0] != "M":
            continue
        _, old, new = ch[P]
        a, b = blobs.info(old), blobs.info(new)
        contract = a is None or b is None or a["sigs"] != b["sigs"] or (after and any(i in ch for i in ifs))
        ev.append({"commit": c, "class": "contract" if contract else "specific",
                   "cost": sum(1 for x in K if x in ch),
                   "ctrl_rate": (sum(1 for x in ctrl if x in ch) / len(ctrl)) if ctrl else None})
        if len(ev) == W:
            break
    return ev


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def rates(ev, k, cls):
    sel = [e for e in ev if e["class"] == cls]
    return (mean([e["cost"] / k for e in sel]), mean([e["ctrl_rate"] for e in sel]), len(sel))


def boot_ci(vals, seed):
    if not vals:
        return [None, None]
    rng = random.Random(seed)
    bs = sorted(sum(vals[rng.randrange(len(vals))] for _ in vals) / len(vals) for _ in range(BOOT))
    return [bs[int(0.025 * BOOT)], bs[int(0.975 * BOOT) - 1]]


def analyze(ivs):
    elig, con = [], []
    for iv in ivs:
        k = len(iv["clients"])
        bs, bc, nbs = rates(iv["before"], k, "specific")
        as_, ac, nas = rates(iv["after"], k, "specific")
        bk, _, nbk = rates(iv["before"], k, "contract")
        ak, _, nak = rates(iv["after"], k, "contract")
        iv["stats"] = {"k": k, "n_before_specific": nbs, "n_after_specific": nas, "n_before_contract": nbk,
                       "n_after_contract": nak, "q_before_specific": bs, "q_after_specific": as_,
                       "q_before_contract": bk, "q_after_contract": ak, "ctrl_before_specific": bc,
                       "ctrl_after_specific": ac}
        if nbs >= MIN_SPEC and nas >= MIN_SPEC:
            elig.append(iv)
            if nbk >= 1 and nak >= 1:
                con.append(iv)
    s = {"interventions_found": len(ivs), "eligible": len(elig), "eligible_distinct_commits":
         len({iv["commit"] for iv in elig}), "with_contract_both": len(con)}
    if len(elig) < MIN_COHORT:
        s.update({"verdict_H1": "INSUFFICIENT_COHORT", "verdict_H2": "INSUFFICIENT_COHORT"})
        return s
    d_spec = [iv["stats"]["q_after_specific"] - iv["stats"]["q_before_specific"] for iv in elig]
    d_ctrl = [iv["stats"]["ctrl_after_specific"] - iv["stats"]["ctrl_before_specific"] for iv in elig
              if iv["stats"]["ctrl_after_specific"] is not None and iv["stats"]["ctrl_before_specific"] is not None]
    D, ci = mean(d_spec), boot_ci(d_spec, SEED)
    s.update({"D_spec": D, "D_spec_boot95": ci, "D_ctrl": mean(d_ctrl), "D_ctrl_boot95": boot_ci(d_ctrl, SEED + 1)})
    s["verdict_H1"] = "PASS" if ci[1] < 0 else ("FALSIFIED" if ci[0] >= 0 else "INCONCLUSIVE")
    s["H1_trend_confounded"] = bool(s["D_ctrl"] is not None and s["D_ctrl"] <= D)
    if con:
        d_con = [iv["stats"]["q_after_contract"] - iv["stats"]["q_before_contract"] for iv in con]
        Dc, cc = mean(d_con), boot_ci(d_con, SEED + 2)
        s.update({"D_con": Dc, "D_con_boot95": cc})
        s["verdict_H2"] = "PASS" if (Dc >= 0 and cc[1] > 0) else ("FALSIFIED" if cc[1] < 0 else "INCONCLUSIVE")
    else:
        s["verdict_H2"] = "INSUFFICIENT_COHORT"
    ks = sorted(iv["stats"]["k"] for iv in elig)
    kmed = ks[len(ks) // 2]
    Dc = s.get("D_con")
    s["median_k"] = kmed
    s["closure_threshold_1_over_k_plus_1"] = 1 / (kmed + 1)
    s["H3_r_star_exploratory"] = (Dc / (Dc - D)) if (Dc is not None and Dc >= 0 and D < 0) else None
    return s


def main(repos):
    t0 = time.time()
    per, all_iv = [], []
    for repo in repos:
        blobs = K1.Blobs(repo)
        hist = history(repo)
        ivs = interventions(repo, blobs, hist)
        for iv in ivs:
            iv["repo"] = repo.rstrip("/").split("/")[-1]
            iv["before"] = window_events(blobs, hist, iv, False)
            iv["after"] = window_events(blobs, hist, iv, True)
        all_iv += ivs
        per.append({"repo": repo.rstrip("/").split("/")[-1], "head": K1.git(repo, "rev-parse", "HEAD").strip(),
                    "commits": len(hist), "interventions": len(ivs)})
    s = analyze(all_iv)
    s.update({"seconds": round(time.time() - t0, 2), "python": sys.version.split()[0], "seed": SEED,
              "window": W, "bootstrap": BOOT})
    for iv in all_iv:
        iv["control_size"] = len(iv.pop("control"))
    json.dump({"summary": s, "repos": per, "interventions": all_iv}, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv[1:])
