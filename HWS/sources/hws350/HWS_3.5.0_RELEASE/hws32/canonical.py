from __future__ import annotations

import numpy as np
import sklearn
from sklearn.cluster import MiniBatchKMeans

from .state import canonical_json_hash


def _standardize(matrix: np.ndarray):
    matrix = np.asarray(matrix, dtype=float)
    if matrix.ndim != 2 or not np.all(np.isfinite(matrix)):
        raise ValueError("features must be a finite two-dimensional matrix")
    median = np.median(matrix, axis=0)
    mad = np.median(np.abs(matrix - median), axis=0)
    scale = np.where(mad > 1e-12, 1.4826 * mad, np.std(matrix, axis=0))
    scale = np.where(scale > 1e-12, scale, 1.0)
    return (matrix - median) / scale, median, scale


def _actual_medoid_index(points: np.ndarray, cluster_indices: np.ndarray, seed: int) -> tuple[int, str]:
    """Return an actual member; exact for moderate clusters, audited approximation otherwise."""
    count = len(points)
    if count <= 1500:
        totals = np.zeros(count, dtype=float)
        for start in range(0, count, 256):
            block = points[start : start + 256]
            distances = np.sqrt(np.sum((block[:, None, :] - points[None, :, :]) ** 2, axis=2))
            totals[start : start + len(block)] = distances.sum(axis=1)
        local = int(np.argmin(totals))
        return int(cluster_indices[local]), "exact_weighted_medoid"

    # Deterministic scalable approximation: candidate set nearest the robust
    # center, scored against a fixed random-access evaluation subset.
    center = np.median(points, axis=0)
    center_distance = np.sum((points - center) ** 2, axis=1)
    candidate_local = np.argsort(center_distance, kind="stable")[: min(256, count)]
    evaluation_local = (
        np.arange(count)
        if count <= 4096
        else np.unique(np.linspace(0, count - 1, num=4096, dtype=int))
    )
    evaluation = points[evaluation_local]
    totals = []
    for local in candidate_local:
        totals.append(float(np.sqrt(np.sum((evaluation - points[local]) ** 2, axis=1)).sum()))
    best = int(candidate_local[int(np.argmin(totals))])
    return int(cluster_indices[best]), "deterministic_sampled_medoid"


def select_joint_canonical(
    features,
    macro_labels,
    feature_weights=None,
    n_clusters: int = 20,
    seed: int = 0,
    *,
    feature_names: list[str] | None = None,
):
    """Macrostate-first, joint-world cluster, actual-realization medoid."""
    matrix = np.asarray(features, dtype=float)
    labels = np.asarray(macro_labels)
    if matrix.ndim != 2 or len(matrix) != len(labels) or len(matrix) == 0:
        raise ValueError("features/macro_labels shape mismatch or empty ensemble")
    if feature_names is not None:
        if len(feature_names) != matrix.shape[1] or len(set(feature_names)) != len(feature_names):
            raise ValueError("feature_names must uniquely label every feature column")
    unique, counts = np.unique(labels, return_counts=True)
    dominant = unique[int(np.argmax(counts))]
    dominant_indices = np.flatnonzero(labels == dominant)
    standardized, _, _ = _standardize(matrix[dominant_indices])
    if feature_weights is not None:
        weights = np.asarray(feature_weights, dtype=float)
        if weights.shape != (matrix.shape[1],) or np.any(weights <= 0) or not np.all(np.isfinite(weights)):
            raise ValueError("feature_weights must be positive and match feature columns")
        standardized = standardized * np.sqrt(weights / np.mean(weights))
    cluster_count = max(1, min(int(n_clusters), len(dominant_indices)))
    if cluster_count == 1:
        cluster_labels = np.zeros(len(dominant_indices), dtype=int)
        selected_cluster = 0
    else:
        model = MiniBatchKMeans(
            n_clusters=cluster_count,
            random_state=int(seed),
            batch_size=min(4096, max(256, len(dominant_indices) // 20)),
            n_init=10,
        )
        cluster_labels = model.fit_predict(standardized)
        sizes = np.bincount(cluster_labels, minlength=cluster_count)
        selected_cluster = int(np.argmax(sizes))
    local_members = np.flatnonzero(cluster_labels == selected_cluster)
    original_members = dominant_indices[local_members]
    sample_index, medoid_method = _actual_medoid_index(
        standardized[local_members], original_members, int(seed)
    )
    feature_row = matrix[sample_index]
    return {
        "selector_schema": "HWS32-CANONICAL-SELECTOR-1",
        "sample_index": int(sample_index),
        "actual_realization": True,
        "macrostate": str(dominant),
        "macrostate_count": int(len(dominant_indices)),
        "cluster_id": selected_cluster,
        "cluster_count": int(len(original_members)),
        "clusters_fitted": cluster_count,
        "representative_method": medoid_method,
        "feature_names_sha256": canonical_json_hash(feature_names or list(range(matrix.shape[1]))),
        "selected_feature_sha256": canonical_json_hash(feature_row.tolist()),
        "seed": int(seed),
        "selector_environment": {
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "selector_algorithm_sha256": canonical_json_hash(
            {
                "schema": "HWS350-ROM-SELECTOR-1",
                "clustering": "MiniBatchKMeans",
                "random_state": int(seed),
                "medoid_large_cluster_evaluation": "deterministic_evenly_spaced_4096",
            }
        ),
    }
