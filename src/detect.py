# -*- coding: utf-8 -*-
"""간격이 같은데 답이 갈리는 자리를 센다. 어느 답이 옳은지는 정하지 않는다.

추출기는 글자 사이가 얼마나 벌어졌는지를 보고 공백을 넣을지 정한다. 그렇다면
같은 문서 안에서 간격이 넓을수록 공백을 받아야 하고, 어딘가에 경계가 하나
있어야 한다.

여기서 재는 것은 그 경계가 있느냐다. 공백을 받은 자리들의 간격과 못 받은
자리들의 간격이 겹치면, 그 문서 안에 경계가 없다는 뜻이다 -- 같은 넓이가
어떤 자리에서는 공백이 되고 어떤 자리에서는 안 된다.

문턱을 안 쓴다. 문턱을 쓰면 그 값이 결과에 들어가고, 그러면 이 저장소가
재려는 것이 바로 그 문턱이라 앞뒤가 맞지 않는다. 대신 문서가 스스로 낸
두 무리를 견준다.
"""
import statistics

# 이 값 아래는 붙어 있는 것으로 본다. 글자끼리 살짝 겹치게 짜는 조판이 있어
# 0 이 아니라 음수까지 내려간다. 겹침 판정에는 안 쓰고, 표에 곁들일 때만 쓴다.
TOUCHING = 0.05


def split(gaps):
    """간격을 두 무리로 가른다 -- 공백을 받은 자리와 못 받은 자리."""
    spoken = [g.gap_em for g in gaps if g.has_space]
    silent = [g.gap_em for g in gaps if not g.has_space]
    return spoken, silent


def overlap(gaps):
    """두 무리가 간격에서 겹치는 정도.

    낸다 --
        경계없음   못 받은 자리 중, 받은 자리들의 10분위보다도 넓은 것의 수
        가장넓은침묵 공백을 못 받은 자리 중 가장 넓은 간격
        가장좁은발화 공백을 받은 자리 중 가장 좁은 간격

    「경계없음」이 0 이면 그 문서에는 경계가 있다 -- 넓은 것은 다 공백을 받았다.
    0 보다 크면 없다 -- 같은 넓이가 두 답을 냈다.
    """
    spoken, silent = split(gaps)
    if not spoken or not silent:
        return None
    p10 = statistics.quantiles(spoken, n=10)[0] if len(spoken) >= 10 else min(spoken)
    return {
        "받은자리": len(spoken),
        "못받은자리": len(silent),
        "경계없음": sum(1 for g in silent if g >= p10),
        "받은자리10분위": p10,
        "가장좁은발화": min(spoken),
        "가장넓은침묵": max(silent),
        "받은자리중앙": statistics.median(spoken),
        "못받은자리중앙": statistics.median(silent),
    }


def valley(gaps, low, high):
    """두 무리 사이 골짜기에 얼마나 있나.

    간격이 조판의 자간 늘림 때문이라면 값이 연속으로 퍼져 골짜기가 두툼하다.
    낱말 사이를 띄운 것이라면 붙은 것과 띄운 것 둘로 갈려 골짜기가 얇다.
    이 함수는 그 골짜기를 셀 뿐 어느 쪽이라고 말하지 않는다.
    """
    n = sum(1 for g in gaps if low <= g.gap_em < high)
    return {"골짜기": n, "구간": (low, high)}


def by_kind(gaps, floor=0.25):
    """글꼴 종류별로, 넓은데 공백을 못 받은 자리와 받은 자리를 따로 센다.

    세 갈래로 나눈다 -- 아무것도 안 나온 자리(침묵), 문서가 실제로 그린 공백
    (진짜), 추출기가 지어 넣은 공백(짐작). 셋을 안 가르면 「추출기가 공백을
    낸다」와 「문서가 공백을 그렸다」가 한 칸에 섞인다.

    글꼴 종류로 가르는 이유는 실측이 알려줬다. 침묵이 Type 3 에 크게 쏠린다.

    floor 는 「넓다」의 기준이다. 이 값이 결과에 들어가므로 표에 같이 적는다.
    """
    out = {}
    for g in gaps:
        if g.gap_em < floor:
            continue
        row = out.setdefault(g.kind, {"침묵": 0, "진짜": 0, "짐작": 0})
        row[g.space or "침묵"] += 1
    return out


def report(gaps):
    """문서 하나의 판정. 잰 것이 없으면 None."""
    if not gaps:
        return None
    ov = overlap(gaps)
    wide = [g for g in gaps if g.gap_em >= TOUCHING]
    out = {
        "글자쌍": len(gaps),
        "간격중앙": statistics.median(g.gap_em for g in gaps),
        "벌어진자리": len(wide),
        "겹침": ov,
    }
    if ov:
        lo = min(ov["가장좁은발화"], ov["받은자리10분위"])
        out["골짜기"] = valley(gaps, TOUCHING, lo)
        out["글꼴고정"] = same_font_flip(gaps)
        out["종류별"] = by_kind(gaps)
        out["예시"] = _examples(gaps, ov)
    return out


def same_font_flip(gaps):
    """글꼴을 고정해도 답이 갈리는가.

    글꼴이 다른 두 자리를 견주면 「글꼴마다 규칙이 다른 것뿐」이라는 반론이
    남는다. 그래서 글꼴별로 나눠, 한 글꼴 안에서 공백을 못 받은 간격이 그
    글꼴이 공백을 준 가장 좁은 간격보다도 넓은 경우를 센다. 그런 자리가 있으면
    글꼴로는 설명이 안 된다.
    """
    by_font = {}
    for g in gaps:
        by_font.setdefault(g.font, ([], []))[0 if g.has_space else 1].append(g)

    flips, worst = 0, None
    for font, (spoken, silent) in by_font.items():
        if not spoken or not silent:
            continue
        floor = min(x.gap_em for x in spoken)          # 이 글꼴이 공백을 준 가장 좁은 간격
        for s in silent:
            if s.gap_em > floor:
                flips += 1
                if worst is None or s.gap_em - floor > worst["차이em"]:
                    near = min((x for x in spoken), key=lambda x: abs(x.gap_em - s.gap_em))
                    worst = {
                        "글꼴": font,
                        "공백없음": {"앞뒤": s.before + s.after, "간격em": round(s.gap_em, 4)},
                        "공백있음": {"앞뒤": near.before + near.after, "간격em": round(near.gap_em, 4)},
                        # 그 글꼴이 공백을 준 가장 좁은 간격. 차이em 은 이 값 기준이다.
                        "그글꼴의최저발화": round(floor, 4),
                        "차이em": round(s.gap_em - floor, 4),
                    }
    return {"같은글꼴뒤집힘": flips, "가장센것": worst}


def _examples(gaps, ov):
    """같은 넓이에서 답이 갈린 짝을 몇 개 집어 보인다. 표보다 이게 빠르다.

    같은 글꼴 짝을 먼저 찾는다 -- 글꼴이 다르면 「글꼴마다 규칙이 다르다」는
    반론이 남아 예시가 제 일을 못 한다.
    """
    spoken = [g for g in gaps if g.has_space]
    silent = sorted((g for g in gaps if not g.has_space), key=lambda g: -g.gap_em)
    out = []
    for s in silent:
        if len(out) >= 3:
            break
        same = [x for x in spoken if x.font == s.font and x.gap_em <= s.gap_em]
        pool = same or [x for x in spoken if x.gap_em <= s.gap_em] or spoken
        near = min(pool, key=lambda g: abs(g.gap_em - s.gap_em), default=None)
        if near is None:
            break
        out.append({
            "공백없음": {"앞뒤": s.before + s.after, "간격em": round(s.gap_em, 4), "글꼴": s.font},
            "공백있음": {"앞뒤": near.before + near.after, "간격em": round(near.gap_em, 4), "글꼴": near.font},
            "같은글꼴": s.font == near.font,
            "차이em": round(s.gap_em - near.gap_em, 4),
        })
    return out


def summarize(rows):
    """문서별 판정을 모은다. 비율은 안 낸다 -- 문서마다 글자쌍 수가 크게 다르다."""
    got = [r for r in rows if r and r.get("겹침")]
    noborder = [r for r in got if r["겹침"]["경계없음"] > 0]
    return {
        "문서": len(rows),
        "두무리가다있는문서": len(got),
        "경계가없는문서": len(noborder),
        "경계없는자리합": sum(r["겹침"]["경계없음"] for r in noborder),
        "골짜기합": sum(r.get("골짜기", {}).get("골짜기", 0) for r in got),
        "글꼴고정해도갈리는문서": sum(1 for r in got if r.get("글꼴고정", {}).get("같은글꼴뒤집힘", 0) > 0),
        "글꼴고정뒤집힘합": sum(r.get("글꼴고정", {}).get("같은글꼴뒤집힘", 0) for r in got),
        "종류별": _merge_kinds(rows),
    }


def _merge_kinds(rows):
    """문서별 종류 집계를 하나로 합친다."""
    out = {}
    for r in rows:
        for kind, v in (r or {}).get("종류별", {}).items():
            row = out.setdefault(kind, {"침묵": 0, "진짜": 0, "짐작": 0})
            for key in ("침묵", "진짜", "짐작"):
                row[key] += v.get(key, 0)
    return out
