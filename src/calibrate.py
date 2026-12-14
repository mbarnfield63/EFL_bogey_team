"""
Fits the per-era constants on the full history and runs the calibration checks (issue #7, issue #18).

fit(): home advantage per era from league results, draw constant c per league tier or cup competition
per era, the cup factor per competition (zero mean shortfall for cup favourites, ADR 0006) and the fixed
non-league rating per era (zero mean shortfall for league sides v non-league sides). Ratings depend on all
four, so the fit alternates with run_elo until the values settle.

report(): the checks, printed by `uv run python main.py --report`. Results go on the calibration ticket.
"""

import numpy as np
import pandas as pd

from src.elo import HOME_ADV, NON_LEAGUE, era, expected_score, run_elo
from src.xp import add_xp, draw_probs, fit_draw_const


def _bisect(f, lo: float, hi: float, n: int = 60) -> float:
    """Root of an increasing function f on [lo, hi]."""
    for _ in range(n):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return (lo + hi) / 2


def _score(gf, ga) -> np.ndarray:
    return np.where(gf > ga, 1.0, np.where(gf == ga, 0.5, 0.0))


def c_keys(m: pd.DataFrame) -> pd.Series:
    """Draw-constant group: league tier or cup competition, per era."""
    group = m.comp.where(m.comp != "league", "tier " + m.tier.astype("Int64").astype(str))
    return group + " " + m.season.map(era).astype(str) + "s"


def fit_home_adv(m: pd.DataFrame) -> dict:
    """era -> home advantage that makes the mean home expected score equal the observed one in league games."""
    lg = m[m.comp.eq("league")]
    out = {}
    for e, g in lg.groupby(lg.season.map(era)):
        diff = (g.home_elo - g.away_elo).to_numpy()
        s = _score(g.home_goals, g.away_goals).mean()
        out[int(e)] = _bisect(lambda ha: expected_score(diff + ha).mean() - s, -400, 400)
    return out


def _v_non_league(m: pd.DataFrame, home_adv: dict):
    """Meetings with exactly one side on the non-league rating, from the league side: rating, home advantage
    in its favour, points, c."""
    one = m[m.home_nl.astype(bool) ^ m.away_nl.astype(bool)]
    home = ~one.home_nl.astype(bool).to_numpy()
    r = np.where(home, one.home_elo, one.away_elo)
    ha = np.where(one.neutral.astype(bool), 0.0, one.season.map(era).map(home_adv).fillna(HOME_ADV)) * np.where(home, 1, -1)
    gf, ga = np.where(home, one.home_goals, one.away_goals), np.where(home, one.away_goals, one.home_goals)
    pts = np.where(gf > ga, 3, np.where(gf == ga, 1, 0))
    return one, r, ha, pts


def _shortfall(w, c, pts):
    d = c * 4 * w * (1 - w)
    return 3 * w - d / 2 - pts


CUPS = ("fa_cup", "league_cup", "efl_trophy")  # play-offs show no favourite bias and keep factor 1 (ADR 0006)


def fit_cup_factor(m: pd.DataFrame, home_adv: dict, c: dict) -> dict:
    """comp -> factor on the rating gap at which the favourite's mean Points shortfall is zero, over cup
    Meetings between two league sides. The favourite is the higher-rated side: picked by expected score, home
    advantage would make the home side favourite as the factor nears 0, and the shortfall would never cross zero."""
    cup = m[m.comp.isin(CUPS) & ~m.home_nl.astype(bool) & ~m.away_nl.astype(bool)]
    out = {}
    for comp, g in cup.groupby("comp"):
        diff = (g.home_elo - g.away_elo).to_numpy()
        ha = np.where(g.neutral.astype(bool), 0.0, g.season.map(era).map(home_adv).fillna(HOME_ADV))
        cc = g.c_key.map(c).to_numpy()
        pts_h = np.where(g.home_goals > g.away_goals, 3, np.where(g.home_goals == g.away_goals, 1, 0))
        pts_a = np.where(g.home_goals < g.away_goals, 3, np.where(g.home_goals == g.away_goals, 1, 0))

        fav = diff >= 0

        def fav_shortfall(lam):
            # the favourite's expected score rises with lam, so its shortfall does too
            w = expected_score(lam * diff + ha)
            return np.where(fav, _shortfall(w, cc, pts_h), _shortfall(1 - w, cc, pts_a)).mean()

        out[comp] = _bisect(fav_shortfall, 0.0, 3.0)
    return out


def fit_non_league(m: pd.DataFrame, home_adv: dict, c: dict, cup_factor: dict) -> dict:
    """era -> fixed non-league rating at which the league side's mean Points shortfall is zero, with the cup
    factor applied (every such Meeting is a cup Meeting)."""
    one, r, ha, pts = _v_non_league(m, home_adv)
    lam = one.comp.map(cup_factor).fillna(1.0).to_numpy()
    cc = one.c_key.map(c).to_numpy()
    e = one.season.map(era).to_numpy()
    out = {}
    for x in np.unique(e):
        i = e == x
        # a stronger non-league side lowers the league side's expected points, so -shortfall rises with nl
        out[int(x)] = _bisect(lambda nl: -_shortfall(expected_score(lam[i] * (r[i] - nl) + ha[i]), cc[i], pts[i]).mean(), 500, 2500)
    return out


def fit(m: pd.DataFrame, rounds: int = 8, tol: float = 0.5):
    """Returns (m with ratings, c_key and expected points, starts, constants)."""
    ha, nl, lam = {}, {}, {}
    for i in range(rounds):
        out, _ = run_elo(m, ha, nl, lam)
        out["c_key"] = c_keys(out)
        c = fit_draw_const(out, by="c_key")
        new_ha = fit_home_adv(out)
        new_lam = fit_cup_factor(out, new_ha, c)
        new_nl = fit_non_league(out, new_ha, c, new_lam)
        change = max(*(abs(v - nl.get(e, NON_LEAGUE)) for e, v in new_nl.items()),
                     *(abs(v - ha.get(e, HOME_ADV)) for e, v in new_ha.items()),
                     # a factor change of 0.01 moves a 400 Elo gap by 4 Elo
                     *(400 * abs(v - lam.get(k, 1.0)) for k, v in new_lam.items()))
        ha, nl, lam = new_ha, new_nl, new_lam
        print(f"fit round {i + 1}: largest change {change:.2f} Elo")
        if change < tol:
            break
    else:
        raise RuntimeError(f"constants did not settle in {rounds} rounds (last change {change:.2f})")
    out, starts = run_elo(m, ha, nl, lam)
    out["c_key"] = c_keys(out)
    c = fit_draw_const(out, by="c_key")
    return add_xp(out, c, by="c_key"), starts, {"home_adv": ha, "non_league": nl, "cup_factor": lam, "draw_c": c}


# --- checks -------------------------------------------------------------------------------------------

def _summary(df: pd.DataFrame, by, col: str) -> pd.DataFrame:
    g = df.groupby(by)[col]
    out = pd.DataFrame({"n": g.size(), "mean": g.mean(), "se": g.std() / np.sqrt(g.size())})
    return out.assign(z=out["mean"] / out.se)


def first_season_bias(m: pd.DataFrame, starts: pd.DataFrame, k: dict) -> pd.DataFrame:
    """Club-season PPG minus PPG expected from ratings frozen at season start (the EFL_pyramid_elo seed
    check), by how the club arrived in its tier and by era."""
    lg = m[m.comp.eq("league")]
    s = starts.set_index(["season", "club"]).start_elo
    sh = s.reindex(pd.MultiIndex.from_arrays([lg.season, lg.home_team])).to_numpy()
    sa = s.reindex(pd.MultiIndex.from_arrays([lg.season, lg.away_team])).to_numpy()
    w = expected_score(sh - sa + lg.season.map(era).map(k["home_adv"]).to_numpy())
    p_h, p_d, p_a = draw_probs(pd.Series(w), pd.Series(lg.c_key.map(k["draw_c"]).to_numpy()))
    xp_h, xp_a = 3 * p_h + p_d, 3 * p_a + p_d
    pts_h = np.where(lg.home_goals > lg.away_goals, 3, np.where(lg.home_goals == lg.away_goals, 1, 0))
    pts_a = np.where(lg.home_goals < lg.away_goals, 3, np.where(lg.home_goals == lg.away_goals, 1, 0))
    sides = pd.concat([
        pd.DataFrame({"season": lg.season.to_numpy(), "club": lg.home_team.to_numpy(), "vs": pts_h - xp_h}),
        pd.DataFrame({"season": lg.season.to_numpy(), "club": lg.away_team.to_numpy(), "vs": pts_a - xp_a}),
    ])
    t = sides.groupby(["season", "club"]).vs.mean().reset_index().merge(starts, on=["season", "club"])
    t = t.sort_values(["club", "season"])
    pos = {s: i for i, s in enumerate(sorted(starts.season.unique()))}  # war gaps are not gaps in play
    prev_tier, prev_season = t.groupby("club").tier.shift(), t.groupby("club").season.shift()
    gap = t.season.map(pos) - prev_season.map(pos)
    t["move"] = np.select(
        [prev_tier.isna(), gap > 1, prev_tier > t.tier, prev_tier < t.tier],
        ["entered", "returned", "promoted", "relegated"], "stayed")
    t["era"] = t.season.map(era)
    return _summary(t[t.move != "stayed"], ["move", "era"], "vs")


def cup_bias(m: pd.DataFrame) -> pd.DataFrame:
    """Points shortfall of the ELO favourite in cup Meetings between two league sides, by competition and era.
    Positive means favourites do worse in cups than their ratings say."""
    cup = m[m.comp.ne("league") & ~m.home_nl.astype(bool) & ~m.away_nl.astype(bool)]
    fav_home = cup.w_roll >= 0.5
    gf = np.where(fav_home, cup.home_goals, cup.away_goals)
    ga = np.where(fav_home, cup.away_goals, cup.home_goals)
    pts = np.where(gf > ga, 3, np.where(gf == ga, 1, 0))
    d = pd.DataFrame({"comp": cup.comp, "era": cup.season.map(era),
                      "shortfall": np.where(fav_home, cup.xp_h, cup.xp_a) - pts})
    return pd.concat([_summary(d, ["comp", "era"], "shortfall"),
                      _summary(d.assign(era="all"), ["comp", "era"], "shortfall")]).sort_index()


def cup_bias_bins(m: pd.DataFrame, starts: pd.DataFrame) -> pd.DataFrame:
    """Leftover cup bias after the cup factor: favourite's Points shortfall per competition, by the favourite's
    expected score and by how many tiers above the underdog it plays (ADR 0006)."""
    cup = m[m.comp.ne("league") & ~m.home_nl.astype(bool) & ~m.away_nl.astype(bool)]
    tier = starts.set_index(["season", "club"]).tier
    th = tier.reindex(pd.MultiIndex.from_arrays([cup.season, cup.home_team])).to_numpy()
    ta = tier.reindex(pd.MultiIndex.from_arrays([cup.season, cup.away_team])).to_numpy()
    fav_home = (cup.w_roll >= 0.5).to_numpy()
    gf = np.where(fav_home, cup.home_goals, cup.away_goals)
    ga = np.where(fav_home, cup.away_goals, cup.home_goals)
    pts = np.where(gf > ga, 3, np.where(gf == ga, 1, 0))
    w = np.where(fav_home, cup.w_roll, 1 - cup.w_roll)
    gap = np.where(fav_home, ta - th, th - ta)  # tiers the favourite plays above the underdog
    d = pd.DataFrame({"comp": cup.comp.to_numpy(), "shortfall": np.where(fav_home, cup.xp_h, cup.xp_a) - pts,
                      "w_fav": pd.cut(w, [0.5, 0.6, 0.8, 1.0], right=False, labels=["<0.6", "0.6-0.8", ">=0.8"]).astype(str),
                      "tier_gap": np.select([gap <= 0, gap == 1], ["<=0", "1"], "2+")})
    return pd.concat([_summary(d.assign(by="w_fav " + d.w_fav), ["comp", "by"], "shortfall"),
                      _summary(d.assign(by="tier_gap " + d.tier_gap), ["comp", "by"], "shortfall")]).sort_index()


def non_league_fit(m: pd.DataFrame, k: dict) -> pd.DataFrame:
    """League side's Points shortfall v the fixed non-league rating, by era: zero in each era by construction."""
    one, r, ha, pts = _v_non_league(m, k["home_adv"])
    nl = one.season.map(era).map(k["non_league"]).to_numpy()
    lam = one.comp.map(k["cup_factor"]).fillna(1.0).to_numpy()
    sf = _shortfall(expected_score(lam * (r - nl) + ha), one.c_key.map(k["draw_c"]).to_numpy(), pts)
    d = pd.DataFrame({"era": one.season.map(era), "shortfall": sf})
    return pd.concat([_summary(d, "era", "shortfall"), _summary(d.assign(era="all"), "era", "shortfall")])


def odds_benchmark(m: pd.DataFrame, c: dict, first: int = 2000) -> pd.DataFrame:
    """Log-loss and Brier of ELO against de-vigged Bet365 odds per tier, league games from `first` on."""
    cols = ["B365H", "B365D", "B365A"]
    d = m[m.comp.eq("league") & (m.season >= first)].dropna(subset=cols)
    d = d[(d[cols] > 1).all(axis=1)]  # some rows carry 0 odds
    inv = 1 / d[cols].to_numpy()
    market = inv / inv.sum(axis=1, keepdims=True)
    p_h, p_d, p_a = draw_probs(d.w_roll, d.c_key.map(c))
    elo = np.stack([p_h, p_d, p_a], axis=1)
    gd = (d.home_goals - d.away_goals).to_numpy()
    y = np.stack([gd > 0, gd == 0, gd < 0], axis=1).astype(float)
    res = pd.DataFrame({"tier": d.tier.astype(int).to_numpy()})
    for name, p in (("elo", elo), ("market", market)):
        res[f"ll_{name}"] = -np.log(np.clip((p * y).sum(axis=1), 1e-12, None))
        res[f"brier_{name}"] = ((p - y) ** 2).sum(axis=1)
    out = res.groupby("tier").mean()
    out.insert(0, "n", res.groupby("tier").size())
    out.loc["all"] = [len(res), *res.drop(columns="tier").mean()]
    return out


def matchup_variance_ci(rows: pd.DataFrame, reps: int = 1000, seed: int = 0) -> dict:
    """sigma^2 and tau^2 (as bogey.matchup_variance) with a 95% bootstrap interval for tau^2. Resamples
    unordered pairs, so a pair of two Clubs counts once although it appears from both sides."""
    g = rows.groupby(["club", "opp"])["shortfall"]
    st = pd.DataFrame({"n": g.size(), "mean": g.mean(), "var": g.var(ddof=1)}).reset_index()
    st = st[st.n >= 2]
    pair = pd.Series([tuple(sorted(p)) for p in zip(st.club, st.opp)], index=st.index)
    code = pd.factorize(pair)[0]
    n, mean, var = st.n.to_numpy(float), st["mean"].to_numpy(), st["var"].to_numpy()

    def tau2(w):
        s2 = (w * (n - 1) * var).sum() / (w * (n - 1)).sum()
        mu = (w * mean).sum() / w.sum()
        return s2, (w * (mean - mu) ** 2).sum() / (w.sum() - 1) - (w * s2 / n).sum() / w.sum()

    sigma2, t = tau2(np.ones_like(n))
    rng = np.random.default_rng(seed)
    k = code.max() + 1
    boot = [tau2(np.bincount(rng.integers(0, k, k), minlength=k)[code].astype(float))[1] for _ in range(reps)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"pairs": int(k), "sigma2": sigma2, "tau2": t, "tau2_lo": lo, "tau2_hi": hi}


def report(m: pd.DataFrame, starts: pd.DataFrame, k: dict, rows: pd.DataFrame) -> None:
    pd.set_option("display.width", 160, "display.max_rows", 200)
    print("\nhome advantage by era:", {e: round(v, 1) for e, v in k["home_adv"].items()})
    print("non-league rating by era:", {e: round(v, 1) for e, v in k["non_league"].items()})
    print("cup factor:", {c: round(v, 3) for c, v in k["cup_factor"].items()})
    c = pd.Series(k["draw_c"])
    print("\ndraw constant c:\n", c.round(3).to_string())
    print("\nfirst-season bias (PPG, frozen pre-season ratings):\n", first_season_bias(m, starts, k).round(3).to_string())
    print("\ncup bias (favourite's Points shortfall per Meeting):\n", cup_bias(m).round(3).to_string())
    print("\nleftover cup bias by favourite's expected score and tier gap:\n", cup_bias_bins(m, starts).round(3).to_string())
    print("\nnon-league fit (league side's Points shortfall per Meeting):\n", non_league_fit(m, k).round(3).to_string())
    print("\nodds benchmark, 2000-01 on:\n", odds_benchmark(m, k["draw_c"]).round(4).to_string())
    v = matchup_variance_ci(rows)
    print(f"\nmatchup variance over {v['pairs']:,} pairs: sigma^2 = {v['sigma2']:.3f}, "
          f"tau^2 = {v['tau2']:.4f} (95% {v['tau2_lo']:.4f} to {v['tau2_hi']:.4f})")
