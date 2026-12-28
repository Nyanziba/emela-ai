"""Small, deliberately incomplete type filter for one or two positional calls.

The compiler resolves traits, effects, module aliases and the actual result type.
Never use this heuristic as a type judgement.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass

import vocabulary


@dataclass(frozen=True)
class Type:
    name: str
    args: tuple[Type, ...] = ()


@dataclass(frozen=True)
class Fn:
    name: str
    inputs: tuple[Type, ...]
    result: Type

    def scoped(self, scope):
        def rename(t):
            name = scope + t.name if t.name.startswith("$") else t.name
            return Type(name, tuple(map(rename, t.args)))

        return Fn(self.name, tuple(map(rename, self.inputs)), rename(self.result))


def fields(source):
    """Top-level commas only, including nested tuples and fn arguments."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    start, closers = 0, []
    for pos, ch in enumerate(source):
        if ch in pairs:
            closers.append(pairs[ch])
            if len(closers) > 16:
                raise ValueError("Type nesting exceeds 16")
        elif ch in ")]}":
            if not closers or closers.pop() != ch:
                raise ValueError("Unmatched type delimiter")
        elif ch == "," and not closers:
            yield source[start:pos].strip()
            start = pos + 1
    if closers:
        raise ValueError("Unclosed type delimiter")
    if source.strip():
        yield source[start:].strip()


def parse(text, params=()):
    text = text.strip()
    if text.startswith("fn("):
        match = re.fullmatch(r"fn\((.*?)\)\s*->\s*(.*)", text)
        if not match:
            raise ValueError(f"Unsupported callback {text}")
        args = [parse(q, params) for q in fields(match[1])]
        return Type("fn", (*args, parse(match[2], params)))
    text = re.split(r"\s+(?:fails|uses)\s+", text, maxsplit=1)[0]
    if text.startswith("(") and text.endswith(")"):
        return Type("tuple", tuple(parse(a, params) for a in fields(text[1:-1])))
    m = re.fullmatch(r"([A-Z]\w*(?:\.[A-Z]\w*)*)(?:\[(.+)\])?", text)
    if not m:
        raise ValueError(f"Unsupported type {text}")
    if m[1] in params:
        return Type("$" + m[1])
    return Type(m[1], tuple(parse(a, params) for a in fields(m[2] or "")))


def signature(name, text):
    text = " ".join(text.split())
    m = re.fullmatch(r"fn (\w+)(?:\[(.*?)\])?\((.*)\) -> (.+)", text)
    if not m or m[1] != name.split(".")[-1]:
        raise ValueError(f"Unsupported signature {text}")
    variables = {a.partition(":")[0].strip() for a in fields(m[2] or "")}
    inputs = tuple(parse(a.partition(":")[2], variables) for a in fields(m[3]))
    return Fn(vocabulary.short_name(name), inputs, parse(m[4], variables))


def resolve(t, mapping):
    while t in mapping:
        t = mapping[t]
    return t


def contains(var, value, mapping):
    value = resolve(value, mapping)
    return value == var or any(contains(var, t, mapping) for t in value.args)


def unify(a, b, mapping):
    """Each caller owns its substitution so unsuccessful paths never affect siblings."""
    a, b = resolve(a, mapping), resolve(b, mapping)
    if a == b:
        return True
    if b.name.startswith("$"):
        a, b = b, a
    if a.name.startswith("$"):
        if contains(a, b, mapping):
            return False
        mapping[a] = b
        return True
    return (
        a.name == b.name
        and len(a.args) == len(b.args)
        and all(unify(x, y, mapping) for x, y in zip(a.args, b.args))
    )


def parameters(text):
    result = {}
    for entry in fields(text):
        name, _, kind = entry.partition(":")
        name = name.strip()
        if not re.fullmatch("[a-z][a-z0-9_]*", name) or name in result:
            raise ValueError("Expected unique name: Type parameters")
        result[name] = parse(kind)
    return result


def call(name, args):
    return name + "(" + ", ".join(args) + ")"


def forms(signatures, arguments, returns):
    """Use every input type with sufficient multiplicity. Same-type names stay interchangeable."""
    variables = parameters(arguments)
    target = parse(returns)
    if len(variables) > 10 or len(signatures) > 32:
        raise ValueError("Narrow the query to at most 32 functions and 10 parameters")
    pool = [signature(n, sig) for n, sig in sorted(signatures.items())]
    short = [f.name for f in pool]
    if len(set(short)) != len(short):
        raise ValueError("Ambiguous short names. Narrow the module selection.")
    if not pool:
        return []
    vocabulary.schema(short, variables)
    names = defaultdict(list)
    for name, t in variables.items():
        names[t].append(name)
    required = Counter(variables.values())
    leaves = {
        t: values[0] if len(values) == 1 else "{" + "|".join(values) + "}"
        for t, values in names.items()
    }
    fuel = 100000

    def fill(slots, subst, used, done):
        nonlocal fuel
        fuel -= 1
        if fuel < 0:
            raise ValueError("Too many type alternatives. Narrow the module selection.")
        if len(slots) < sum((required - used).values()):
            return
        if not slots:
            yield done
            return
        expected = resolve(slots[0], subst)
        for t, label in leaves.items():
            branch = dict(subst)
            if unify(expected, t, branch):
                yield from fill(slots[1:], branch, used + Counter([t]), done + [label])
        if expected.name == "fn":
            for callback in pool:
                cb = callback.scoped(f"$cb{len(done)}")
                branch = dict(subst)
                if unify(expected, Type("fn", (*cb.inputs, cb.result)), branch):
                    yield from fill(slots[1:], branch, used, done + [cb.name])

    def candidates():
        nested = [f.scoped("$child") for f in pool]
        for fn in pool:
            if len(fn.inputs) > 12:
                raise ValueError("At most 12 arguments per call")
            root = {}
            if not unify(fn.result, target, root):
                continue
            for args in fill(fn.inputs, root, Counter(), []):
                yield call(fn.name, args)
            for i, ty in enumerate(fn.inputs):
                for child in nested:
                    branch = dict(root)
                    if not unify(ty, child.result, branch):
                        continue
                    slots = (*fn.inputs[:i], *child.inputs, *fn.inputs[i + 1 :])
                    for args in fill(slots, branch, Counter(), []):
                        j = i + len(child.inputs)
                        inside = call(child.name, args[i:j])
                        yield call(fn.name, [*args[:i], inside, *args[j:]])

    return sorted(set(candidates()), key=lambda s: (s.count("("), s))


def schema(signatures, arguments, returns):
    choices = forms(signatures, arguments, returns)
    if not choices:
        raise ValueError("No matching one- or two-call form. Try --schema --vars instead.")

    def pattern(expr):
        # All user-provided identifiers were checked by vocabulary.schema.
        return (
            expr.replace(".", r"\.")
            .replace("(", r"\(")
            .replace(")", r"\)")
            .replace("{", "(")
            .replace("}", ")")
        )

    constraint = "^(" + "|".join(map(pattern, choices)) + ")$"
    if len(constraint) > 16384:
        raise ValueError("Narrow the query before supplying this schema to a model")
    return {
        **vocabulary.ANSWER_SCHEMA,
        "properties": {"expr": {"type": "string", "pattern": constraint}},
    }
