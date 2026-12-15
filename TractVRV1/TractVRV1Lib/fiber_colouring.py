import colorsys

import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

SCHEMES = ("Direction", "Radial", "Length", "Distinct", "Clusters")
HINTS = {
    "Direction": "red L-R, green A-P, blue S-I",
    "Radial": "core blue, edge violet",
    "Length": "short blue, long violet",
    "Distinct": "each fiber its own colour",
    "Clusters": "one colour per group, grey strays",
}
ARRAY_NAME = "TractVR colour"
RAMP_STEPS = 256
RAMP_STOPS = np.array([(0.20, 0.40, 1.00), (0.00, 0.85, 0.95), (0.10, 0.80, 0.20), (1.00, 0.90, 0.10),
                       (1.00, 0.55, 0.05), (0.90, 0.10, 0.10), (0.95, 0.15, 0.80), (0.85, 0.65, 1.00)])
GOLDEN = 0.6180339887
DISTINCT_HUES = 256
DISTINCT_BRIGHTNESS = (1.0, 0.72, 0.5)
RADIAL_SLICES = 12
ESTIMATE_POINTS = 200_000
DENSITY_BIN_MM = 1.0
DENSITY_SIGMA_MM = 1.5
CLUSTER_POINTS = 12
CLUSTER_DISTANCE_MM = 10.0
CLUSTER_SAMPLE = 2000
CLUSTER_MIN_FIBERS = 5
CLUSTER_GREY = (0.5, 0.5, 0.5)


class Fibers:
    def __init__(self, polyData):
        lines = polyData.GetLines()
        self.pointCount = polyData.GetNumberOfPoints()
        if lines is None or lines.GetNumberOfCells() == 0 or self.pointCount == 0:
            self.offsets = np.zeros(1, np.int64)
            self.conn = np.zeros(0, np.int64)
        else:
            self.offsets = vtk_to_numpy(lines.GetOffsetsArray()).astype(np.int64)
            self.conn = vtk_to_numpy(lines.GetConnectivityArray()).astype(np.int64)
        self.counts = np.diff(self.offsets)
        self.count = len(self.counts)
        points = vtk_to_numpy(polyData.GetPoints().GetData()).astype(float) if self.pointCount else np.zeros((0, 3))
        self.points = points[self.conn]
        self.fiberOfPoint = np.repeat(np.arange(self.count), self.counts)
        self.starts = self.offsets[:-1]
        self.weights = 1.0 / np.maximum(self.counts, 1)[self.fiberOfPoint]
        self.nonEmpty = self.counts > 0

    def mean(self, values):
        divisor = np.maximum(self.counts, 1)
        if values.ndim == 1:
            return np.bincount(self.fiberOfPoint, values, self.count) / divisor
        return np.stack([np.bincount(self.fiberOfPoint, values[:, k], self.count) for k in range(values.shape[1])], 1) / divisor[:, None]

    def segmentLengths(self):
        if len(self.points) < 2:
            return np.zeros(len(self.points))
        seg = np.linalg.norm(np.diff(self.points, axis=0), axis=1)
        sameFiber = self.fiberOfPoint[1:] == self.fiberOfPoint[:-1]
        return np.where(sameFiber, seg, 0.0)

    def lengths(self):
        if len(self.points) < 2:
            return np.zeros(self.count)
        return np.bincount(self.fiberOfPoint[1:], self.segmentLengths(), self.count)

    def arcFromStart(self):
        arc = np.zeros(len(self.points))
        if len(self.points) > 1:
            arc[1:] = np.cumsum(self.segmentLengths())
        startArc = arc[self.starts[self.nonEmpty]]
        base = np.zeros(self.count)
        base[self.nonEmpty] = startArc
        return arc - base[self.fiberOfPoint]


def ramp(t):
    x = np.clip(np.asarray(t, float), 0.0, 1.0) * (len(RAMP_STOPS) - 1)
    i = np.minimum(x.astype(int), len(RAMP_STOPS) - 2)
    f = (x - i)[:, None]
    return RAMP_STOPS[i] * (1.0 - f) + RAMP_STOPS[i + 1] * f


def rankBins(values, steps=RAMP_STEPS):
    n = len(values)
    if n == 0:
        return np.zeros(0, int)
    order = np.argsort(values, kind="stable")
    ranks = np.empty(n)
    ranks[order] = np.arange(n)
    return np.minimum((ranks / max(n - 1, 1) * steps).astype(int), steps - 1)


def rampTable():
    return ramp(np.linspace(0.0, 1.0, RAMP_STEPS))


def mainAxes(points, weights):
    centre = (points * weights[:, None]).sum(0) / weights.sum()
    d = points - centre
    cov = (d * weights[:, None]).T @ d / weights.sum()
    _, vecs = np.linalg.eigh(cov)
    return centre, vecs[:, 2], vecs[:, 1], vecs[:, 0]


def densityPeak(u, v, w):
    low = np.array([u.min(), v.min()]) - 3 * DENSITY_SIGMA_MM
    high = np.array([u.max(), v.max()]) + 3 * DENSITY_SIGMA_MM
    nx, ny = (((high - low) / DENSITY_BIN_MM).astype(int) + 1)
    grid = np.zeros((nx, ny))
    np.add.at(grid, (((u - low[0]) / DENSITY_BIN_MM).astype(int), ((v - low[1]) / DENSITY_BIN_MM).astype(int)), w)
    reach = int(3 * DENSITY_SIGMA_MM / DENSITY_BIN_MM)
    k = np.arange(-reach, reach + 1) * DENSITY_BIN_MM
    kernel = np.exp(-0.5 * (k / DENSITY_SIGMA_MM) ** 2)
    kernel /= kernel.sum()
    grid = np.apply_along_axis(lambda r: np.convolve(r, kernel, "same"), 0, grid)
    grid = np.apply_along_axis(lambda r: np.convolve(r, kernel, "same"), 1, grid)
    i, j = np.unravel_index(grid.argmax(), grid.shape)
    return low[0] + (i + 0.5) * DENSITY_BIN_MM, low[1] + (j + 0.5) * DENSITY_BIN_MM


def radialDistances(fibers):
    step = max(1, len(fibers.points) // ESTIMATE_POINTS)
    sample, sampleWeights = fibers.points[::step], fibers.weights[::step]
    centre, e1, e2, e3 = mainAxes(sample, sampleWeights)
    d = sample - centre
    along, u, v = d @ e1, d @ e2, d @ e3
    order = np.argsort(along, kind="stable")
    mids, peakU, peakV = [], [], []
    for part in np.array_split(order, RADIAL_SLICES):
        if len(part) == 0:
            continue
        pu, pv = densityPeak(u[part], v[part], sampleWeights[part])
        mids.append(along[part].mean())
        peakU.append(pu)
        peakV.append(pv)
    d = fibers.points - centre
    along = d @ e1
    du = d @ e2 - np.interp(along, mids, peakU)
    dv = d @ e3 - np.interp(along, mids, peakV)
    return fibers.mean(np.hypot(du, dv))


def resampled(fibers, count=CLUSTER_POINTS):
    arc = fibers.arcFromStart()
    lengths = fibers.lengths()
    key = fibers.fiberOfPoint + arc / np.maximum(lengths, 1e-9)[fibers.fiberOfPoint] * (1.0 - 1e-9)
    frac = np.linspace(0.0, 1.0 - 1e-9, count)
    targets = (np.arange(fibers.count)[:, None] + frac[None, :]).ravel()
    idx = np.searchsorted(key, targets, side="right") - 1
    start = np.repeat(fibers.starts, count)
    last = np.repeat(fibers.starts + np.maximum(fibers.counts, 1) - 1, count)
    idx = np.clip(idx, start, np.maximum(last - 1, start))
    nxt = np.minimum(idx + 1, last)
    span = key[nxt] - key[idx]
    t = np.where(span > 0, (targets - key[idx]) / np.where(span > 0, span, 1.0), 0.0)
    t = np.clip(t, 0.0, 1.0)[:, None]
    out = fibers.points[idx] * (1.0 - t) + fibers.points[nxt] * t
    return out.reshape(fibers.count, count, 3)


def clusterLabels(fibers):
    tracks = resampled(fibers)
    n = fibers.count
    sample = np.unique(np.linspace(0, n - 1, min(n, CLUSTER_SAMPLE)).astype(int))
    capacity = len(sample)
    sums = np.zeros((capacity, CLUSTER_POINTS, 3))
    centroids = np.zeros((capacity, CLUSTER_POINTS, 3))
    sizes = np.zeros(capacity)
    used = 0
    for f in sample:
        both = np.stack([tracks[f], tracks[f][::-1]])
        if used:
            diff = centroids[None, :used] - both[:, None]
            distance = np.sqrt(np.einsum("ocpk,ocpk->ocp", diff, diff)).mean(2)
            nearest = distance.min(0)
            best = int(nearest.argmin())
            if nearest[best] < CLUSTER_DISTANCE_MM:
                sums[best] += both[int(distance[1, best] < distance[0, best])]
                sizes[best] += 1
                centroids[best] = sums[best] / sizes[best]
                continue
        sums[used] = tracks[f]
        centroids[used] = tracks[f]
        sizes[used] = 1
        used += 1
    centroids = centroids[:used]
    labels = np.empty(n, int)
    chunk = max(1, 2_000_000 // max(len(centroids) * CLUSTER_POINTS * 3, 1))
    for s in range(0, n, chunk):
        part = tracks[s:s + chunk]
        diff = centroids[None] - part[:, None]
        direct = np.sqrt(np.einsum("fcpk,fcpk->fcp", diff, diff)).mean(2)
        diff = centroids[None] - part[:, None, ::-1]
        flipped = np.sqrt(np.einsum("fcpk,fcpk->fcp", diff, diff)).mean(2)
        labels[s:s + chunk] = np.minimum(direct, flipped).argmin(1)
    return labels


def _hue(h, brightness=1.0):
    return colorsys.hsv_to_rgb(h % 1.0, 1.0, brightness)


def distinctTable():
    return np.array([_hue((k // 3) / DISTINCT_HUES, DISTINCT_BRIGHTNESS[k % 3])
                     for k in range(DISTINCT_HUES * 3)])


def fiberValues(scheme, fibers):
    n = fibers.count
    if scheme == "Radial":
        return rankBins(radialDistances(fibers)), rampTable()
    if scheme == "Length":
        return rankBins(fibers.lengths()), rampTable()
    if scheme == "Distinct":
        i = np.arange(n)
        hue = (np.round((i * GOLDEN) % 1.0 * DISTINCT_HUES).astype(int)) % DISTINCT_HUES
        return hue * 3 + i % 3, distinctTable()
    if scheme == "Clusters":
        labels = clusterLabels(fibers)
        sizes = np.bincount(labels)
        order = np.argsort(-sizes, kind="stable")
        big = [g for g in order if sizes[g] >= CLUSTER_MIN_FIBERS]
        index = np.zeros(len(sizes), int)
        for rank, g in enumerate(big):
            index[g] = rank + 1
        table = np.array([CLUSTER_GREY] + [_hue(rank * GOLDEN) for rank in range(len(big))])
        return index[labels], table
    raise ValueError(f"unknown colouring scheme {scheme}")


def colourPolyData(scheme, polyData):
    fibers = Fibers(polyData)
    if fibers.count == 0 or len(fibers.points) == 0:
        values, table = np.zeros(fibers.count, int), rampTable()
    else:
        values, table = fiberValues(scheme, fibers)
    perPoint = np.zeros(fibers.pointCount, np.float32)
    perPoint[fibers.conn] = np.repeat(values, fibers.counts).astype(np.float32)
    array = numpy_to_vtk(perPoint, deep=1, array_type=vtk.VTK_FLOAT)
    array.SetName(ARRAY_NAME)
    polyData.GetPointData().AddArray(array)
    polyData.Modified()
    return values, table
