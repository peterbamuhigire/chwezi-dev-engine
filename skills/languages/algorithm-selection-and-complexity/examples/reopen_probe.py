"""Check route estimates on a finite nonnegative graph. Run with Python 3."""
from heapq import heappop, heappush
from itertools import permutations


def solve(edges, estimate, reopen):
    front = [(estimate['shop'], 0, 'shop')]
    best = {'shop': 0}
    expanded = set()
    while front:
        _, cost, here = heappop(front)
        if cost != best[here] or (not reopen and here in expanded):
            continue
        if here == 'site':
            return cost
        expanded.add(here)
        for (start, end), weight in edges.items():
            if start == here and cost + weight < best.get(end, float('inf')):
                best[end] = cost + weight
                heappush(front, (best[end] + estimate[end], best[end], end))
    return None


def exact(edges):
    costs = []
    for count in range(3):
        for middle in permutations(('depot', 'gate'), count):
            way = ('shop', *middle, 'site')
            steps = tuple(zip(way, way[1:]))
            if all(step in edges for step in steps):
                costs.append(sum(edges[step] for step in steps))
    return min(costs, default=None)


if __name__ == '__main__':
    edges = {('shop', 'depot'): 4, ('shop', 'gate'): 2, ('gate', 'depot'): 1, ('depot', 'site'): 4}
    for label, estimate in [('inconsistent', [0, 0, 5, 0]), ('consistent', [0, 4, 5, 0]), ('zero', [0]*4)]:
        h = dict(zip(('shop', 'depot', 'gate', 'site'), estimate))
        closed, reopened = (solve(edges, h, flag) for flag in (False, True))
        expected = exact(edges)
        assert reopened == expected == 7
        assert closed == (8 if label == 'inconsistent' else expected)
        print(label, 'closed', closed, 'reopened', reopened, 'oracle', expected)
