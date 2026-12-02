"""Phase 2 - Parcel prioritisation: sorting algorithms.

All four sorts take a list and a `key` function and return a NEW sorted
list (the input is never changed).  The planner uses merge sort because it
is O(n log n) in every case AND stable: two parcels with the same deadline
keep their original order, so the result is predictable.

| Algorithm      | Best       | Average    | Worst      | Extra space | Stable |
|----------------|------------|------------|------------|-------------|--------|
| Insertion sort | O(n)       | O(n^2)     | O(n^2)     | O(1)        | yes    |
| Merge sort     | O(n log n) | O(n log n) | O(n log n) | O(n)        | yes    |
| Quick sort     | O(n log n) | O(n log n) | O(n^2)     | O(log n)    | no     |
| Heap sort      | O(n log n) | O(n log n) | O(n log n) | O(1)*       | no     |

(*) our heap sort copies the input first so the caller's list is untouched.
"""

import random


def _identity(item):
    return item


# --------------------------------------------------------------------------
# Insertion sort - O(n^2); fast only for tiny or nearly-sorted lists.
# --------------------------------------------------------------------------
def insertion_sort(items, key=_identity):
    result = list(items)
    for i in range(1, len(result)):
        current = result[i]
        current_key = key(current)
        j = i - 1
        # Shift every larger element one place to the right.
        while j >= 0 and key(result[j]) > current_key:
            result[j + 1] = result[j]
            j -= 1
        result[j + 1] = current
    return result


# --------------------------------------------------------------------------
# Merge sort - divide and conquer, T(n) = 2T(n/2) + O(n) = O(n log n).
# --------------------------------------------------------------------------
def merge_sort(items, key=_identity):
    items = list(items)
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)
    return _merge(left, right, key)


def _merge(left, right, key):
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        # "<=" (not "<") takes from the left half on ties -> stable sort.
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


# --------------------------------------------------------------------------
# Quick sort - random pivot, three-way partition (handles duplicate keys).
# Expected O(n log n); worst case O(n^2) is very unlikely with a random pivot.
# --------------------------------------------------------------------------
def quick_sort(items, key=_identity, rng=None):
    rng = rng or random.Random(0)
    items = list(items)
    if len(items) <= 1:
        return items
    pivot_key = key(items[rng.randrange(len(items))])
    less, equal, greater = [], [], []
    for item in items:
        k = key(item)
        if k < pivot_key:
            less.append(item)
        elif k > pivot_key:
            greater.append(item)
        else:
            equal.append(item)
    return quick_sort(less, key, rng) + equal + quick_sort(greater, key, rng)


# --------------------------------------------------------------------------
# Heap sort - build a max-heap in O(n), then extract the max n times.
# --------------------------------------------------------------------------
def heap_sort(items, key=_identity):
    arr = list(items)
    n = len(arr)

    def sift_down(start, end):
        """Push arr[start] down until the max-heap property holds."""
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                return
            # Pick the larger child.
            if child + 1 <= end and key(arr[child]) < key(arr[child + 1]):
                child += 1
            if key(arr[root]) < key(arr[child]):
                arr[root], arr[child] = arr[child], arr[root]
                root = child
            else:
                return

    for start in range(n // 2 - 1, -1, -1):   # heapify
        sift_down(start, n - 1)
    for end in range(n - 1, 0, -1):           # move max to the back
        arr[0], arr[end] = arr[end], arr[0]
        sift_down(0, end - 1)
    return arr


SORTS = {
    "merge": merge_sort,
    "quick": quick_sort,
    "heap": heap_sort,
    "insertion": insertion_sort,
}


def parcel_sort_key(parcel):
    """Earliest deadline first; on a tie, the higher priority (1) first."""
    return (parcel.deadline, parcel.priority, parcel.parcel_id)


def prioritise(parcels, algorithm="merge"):
    """Return the parcels ordered by deadline, then priority."""
    return SORTS[algorithm](parcels, key=parcel_sort_key)
