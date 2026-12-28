"""Additional coordinate tasks. This generator has no access to the order checker."""

import argparse
import json
import random
from itertools import permutations

import grade

# height, width, column, row, flat index. The fourth set deliberately uses other names.
NAMES = [
    ("height", "width", "x", "y", "i"),
    ("rows", "cols", "col", "row", "index"),
    ("h", "w", "x", "y", "idx"),
    ("ny", "nx", "u", "v", "k"),
]
# Tuples are in the order specified in the second column.
PROBLEMS = [
    (
        "storage",
        "hw",
        "全要素数を求め、負の寸法や Int の上限超過なら失敗する。",
        "Grid.size({h}, {w})",
        [
            ((6, 2), "12"),
            ((0, 9), "0"),
            ((-2, 5), "!InvalidShape(-2,5)"),
            ((46341, 46341), "!InvalidShape(46341,46341)"),
        ],
    ),
    (
        "at",
        "hwxy",
        "列 {x}、行 {y} の行優先の添字を求める。",
        "Grid.offset({h}, {w}, {y}, {x})",
        [
            ((3, 5, 2, 2), "12"),
            ((3, 5, 3, 1), "8"),
            ((1, 4, 4, 0), "!InvalidCell(0,4)"),
            ((3, 0, 0, 0), "!InvalidCell(0,0)"),
        ],
    ),
    (
        "sample",
        "bhwxy",
        "行優先の {b} から列 {x}、行 {y} の値を読む。要素数も検査する。",
        "Grid.get({b}, {h}, {w}, {y}, {x})",
        [
            (([5, 4, 1, 2, 7, 9], 3, 2, 1, 0), "4"),
            (([0, 1, 2, 3, 4, 5], 2, 3, 2, 1), "5"),
            (([8], 2, 3, 0, 0), "!WrongLength(6,1)"),
            (([9, 7], 1, 2, 0, 1), "!InvalidCell(1,0)"),
        ],
    ),
    (
        "locate",
        "hwi",
        "行優先の添字 {i} を (行, 列) に直す。",
        "Grid.position({h}, {w}, {i})",
        [
            ((2, 6, 3), "(0,3)"),
            ((3, 2, 4), "(2,0)"),
            ((0, 5, 0), "!InvalidIndex(0)"),
            ((4, 2, -3), "!InvalidIndex(-3)"),
        ],
    ),
    (
        "rotate",
        "hwi",
        "元の行優先の添字 {i} を、転置後の行優先の添字に直す。",
        "Grid.transpose_index({h}, {w}, {i})",
        [
            ((2, 5, 3), "6"),
            ((4, 3, 6), "2"),
            ((2, 4, 8), "!InvalidIndex(8)"),
            ((1, -2, 0), "!InvalidShape(1,-2)"),
        ],
    ),
    (
        "span",
        "hwy",
        "行 {y} が占める行優先の半開区間 (先頭, 終端) を返す。",
        "Grid.row_range({h}, {w}, {y})",
        [
            ((4, 3, 0), "(0,3)"),
            ((2, 6, 1), "(6,12)"),
            ((3, 0, 2), "(0,0)"),
            ((2, 6, 2), "!InvalidRow(2)"),
        ],
    ),
    (
        "moved",
        "hwxy",
        "元の列 {x}、行 {y} の点を転置した後の行優先の添字を返す。",
        "Grid.transpose_index({h}, {w}, Grid.offset({h}, {w}, {y}, {x}))",
        [
            ((2, 4, 3, 1), "7"),
            ((4, 3, 1, 2), "6"),
            ((2, 3, -1, 0), "!InvalidCell(0,-1)"),
            ((2, 3, 3, 1), "!InvalidCell(1,3)"),
        ],
    ),
    (
        "moved_pair",
        "hwi",
        "行優先の添字 {i} の点を転置した後の (行, 列) を返す。",
        "Grid.position({w}, {h}, Grid.transpose_index({h}, {w}, {i}))",
        [
            ((2, 7, 5), "(5,0)"),
            ((5, 2, 6), "(0,3)"),
            ((3, 0, 0), "!InvalidIndex(0)"),
            ((3, 1, -1), "!InvalidIndex(-1)"),
        ],
    ),
    (
        "restored",
        "hwi",
        "行優先の添字 {i} を 2 回転置した添字にする。元の範囲外は失敗する。",
        "Grid.transpose_index({w}, {h}, Grid.transpose_index({h}, {w}, {i}))",
        [
            ((3, 5, 9), "9"),
            ((2, 3, 1), "1"),
            ((0, 2, 0), "!InvalidIndex(0)"),
            ((-1, 2, 4), "!InvalidShape(-1,2)"),
        ],
    ),
]


def render(value):
    if isinstance(value, list):
        return f"Array.from_list({value})"
    return str(value)


def tasks():
    rng = random.Random(351)
    for key, roles, description, answer, cases in PROBLEMS:
        orders = list(permutations(range(len(roles))))
        rng.shuffle(orders)
        for n, labels in enumerate(NAMES):
            var = dict(zip("hwxyi", labels, strict=True), b="samples")
            order = orders[n % len(orders)]
            params = [
                var[roles[j]] + (": Array[Int]" if roles[j] == "b" else ": Int") for j in order
            ]
            yield {
                "id": f"{key}_{n + 1}",
                "groups": ["grid"],
                "parameters": ", ".join(params),
                "type": "(Int, Int)" if cases[0][1].startswith("(") else "Int",
                "goal": ("高さ {h}、幅 {w} の画像。" + description).format(**var),
                "reference": answer.format(**var),
                "cases": [
                    [", ".join(render(args[j]) for j in order), value] for args, value in cases
                ],
            }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    target = grade.SUITES["images"]
    source = json.dumps(list(tasks()), ensure_ascii=False, indent=2) + "\n"
    if parser.parse_args().check:
        if target.read_text(encoding="utf-8") != source:
            raise SystemExit("Image tasks changed")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")
