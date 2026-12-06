"""Strict JSON at the trace-review boundary; ambiguous objects are not repaired."""
import json
import math


def loads(raw):
    def object_pairs(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate JSON key")
        return obj

    def finite(token):
        number = float(token)
        if not math.isfinite(number):
            raise ValueError("non-finite JSON number")
        return number

    return json.loads(raw, object_pairs_hook=object_pairs, parse_constant=finite, parse_float=finite)
