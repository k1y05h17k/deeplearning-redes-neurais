import hashlib
import math
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import tensorflow as tf

from deeplearning_redes_neurais import pipeline
from deeplearning_redes_neurais.pipeline import PipelineError, augment, decode, image_dataset
from deeplearning_redes_neurais.splits import Row, SplitError, write_csv


def _noise(height: int = 256, width: int = 256, channels: int = 3) -> np.ndarray:
    generator = np.random.default_rng(height * width + channels)
    return generator.integers(0, 256, (height, width, channels), dtype=np.uint8)


@pytest.fixture
def source(tmp_path: Path) -> tuple[list[Row], Path]:
    """24 train, 5 val, 3 test and 1 excluded image; the test files do not exist."""
    rows = []
    counts = {"train": 24, "val": 5, "test": 3, "excluded": 1}
    for split, count in counts.items():
        for number in range(count):
            path = f"raw/color/A/{split}{number}.png"
            rows.append(Row(path, "A", number, path, "mapped", split, path))
            if split != "test":
                target = tmp_path / path
                target.parent.mkdir(parents=True, exist_ok=True)
                tf.io.write_file(str(target), tf.io.encode_png(_noise(16, 16 + len(rows))))
    return rows, tmp_path


def _collect(dataset: Any) -> tuple[np.ndarray, np.ndarray]:
    images, labels = zip(*[(x.numpy(), y.numpy()) for x, y in dataset], strict=True)
    return np.concatenate(images), np.concatenate(labels)


@pytest.mark.parametrize("split", ["train", "val"])
@pytest.mark.parametrize("cache", [False, True])
def test_contract(source: tuple[list[Row], Path], split: str, cache: bool) -> None:
    rows, root = source

    dataset = image_dataset(
        rows, root, split, batch_size=4, seed=1, augmented=split == "train", cache=cache
    )

    assert dataset.element_spec[0].shape.as_list() == [None, 224, 224, 3]
    assert dataset.element_spec[0].dtype == tf.float32
    assert dataset.element_spec[1].dtype == tf.int32
    images, labels = _collect(dataset)
    assert images.dtype == np.float32 and images.shape[1:] == (224, 224, 3)
    assert images.min() >= 0 and images.max() <= 255
    assert images.max() > 2  # not normalized: each model does it (ADR-0006)
    expected = [row.label for row in rows if row.split == split]
    assert sorted(labels.tolist()) == expected  # each image once, no excluded or test image


def test_batches_and_image_size(source: tuple[list[Row], Path]) -> None:
    rows, root = source

    shapes = [
        tuple(x.shape) for x, _ in image_dataset(rows, root, "val", batch_size=4, seed=1, size=32)
    ]

    assert shapes == [(4, 32, 32, 3), (1, 32, 32, 3)]


def test_images_keep_their_labels(tmp_path: Path) -> None:
    rows = []
    for label in range(20):
        path = f"{label}.png"
        image = np.full((8, 8, 3), 12 * label, np.uint8)
        tf.io.write_file(str(tmp_path / path), tf.io.encode_png(image))
        rows.append(Row(path, "A", label, path, "mapped", "train", path))

    images, labels = _collect(image_dataset(rows, tmp_path, "train", batch_size=3, seed=5, size=8))

    np.testing.assert_allclose(images.mean(axis=(1, 2, 3)), 12.0 * labels)


@pytest.mark.parametrize(
    ("encode", "channels"),
    [
        (tf.io.encode_png, 4),
        (tf.io.encode_png, 3),
        (tf.io.encode_png, 1),
        (tf.io.encode_jpeg, 3),
        (tf.io.encode_jpeg, 1),
    ],
)
@pytest.mark.parametrize("shape", [(256, 256), (466, 512), (100, 300)])
def test_decode_accepts_the_formats_of_the_source(
    encode: Callable[[Any], Any], channels: int, shape: tuple[int, int]
) -> None:
    image = decode(encode(_noise(*shape, channels)))

    assert image.shape == (224, 224, 3) and image.dtype == tf.float32
    assert float(tf.reduce_min(image)) >= 0 and float(tf.reduce_max(image)) <= 255
    if channels == 1:
        np.testing.assert_array_equal(image[..., 0], image[..., 2])


def test_decode_drops_alpha_and_keeps_rgb_order() -> None:
    color = np.zeros((224, 224, 4), np.uint8)
    color[...] = (200, 100, 50, 7)

    image = decode(tf.io.encode_png(color)).numpy()

    np.testing.assert_array_equal(image, np.broadcast_to([200, 100, 50], image.shape))


def test_decode_resizes_bilinearly() -> None:
    original = _noise()

    image = decode(tf.io.encode_png(original))

    np.testing.assert_allclose(image, tf.image.resize(original, [224, 224], "bilinear"))


def test_decode_fails_on_a_corrupt_image() -> None:
    with pytest.raises(tf.errors.InvalidArgumentError):
        decode(tf.constant(b"not an image"))


def test_validation_is_deterministic_and_ordered(source: tuple[list[Row], Path]) -> None:
    rows, root = source
    dataset = image_dataset(rows, root, "val", batch_size=2, seed=1)

    first, labels = _collect(dataset)
    second, _ = _collect(dataset)
    other, _ = _collect(image_dataset(rows, root, "val", batch_size=2, seed=99))

    assert labels.tolist() == [0, 1, 2, 3, 4]
    _, reverse = _collect(image_dataset(rows[::-1], root, "val", batch_size=2, seed=1))
    assert reverse.tolist() == [4, 3, 2, 1, 0]  # the order of the rows, not of the labels
    np.testing.assert_array_equal(first, second)
    np.testing.assert_array_equal(first, other)
    plain = np.stack([decode(tf.io.read_file(str(root / r.path))) for r in rows[24:29]])
    np.testing.assert_array_equal(first, plain)


def test_train_without_augmentation_returns_the_decoded_images(
    source: tuple[list[Row], Path],
) -> None:
    rows, root = source

    images, labels = _collect(image_dataset(rows, root, "train", batch_size=8, seed=1))

    plain = np.stack([decode(tf.io.read_file(str(root / r.path))) for r in rows[:24]])
    np.testing.assert_array_equal(images, plain[labels])
    assert labels.tolist() != sorted(labels.tolist())  # shuffled


def test_train_is_shuffled_over_the_whole_split(source: tuple[list[Row], Path]) -> None:
    """The split is sorted by class: a small buffer would give batches of almost one class."""
    rows, root = source

    first = []
    for seed in range(60):
        dataset = image_dataset(rows, root, "train", batch_size=1, seed=seed, size=8)
        first += [int(labels[0]) for _, labels in dataset.take(1)]

    assert min(first) < 4 and max(first) >= 20  # a buffer of n starts below n


def test_shuffle_buffer_holds_the_whole_split(
    source: tuple[list[Row], Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A fixed buffer would pass with this small fixture and be partial over the real train."""
    rows, root = source
    buffers = []
    shuffle = tf.data.Dataset.shuffle

    def spy(self: Any, buffer_size: int, **options: Any) -> Any:
        buffers.append(buffer_size)
        return shuffle(self, buffer_size, **options)

    monkeypatch.setattr(tf.data.Dataset, "shuffle", spy)
    for count in (10, 40_000):  # more than the real train
        image_dataset(rows[:1] * count, root, "train", batch_size=2, seed=1, size=8)

    assert buffers == [10, 40_000]


@pytest.mark.parametrize("seed", [7, 8])
def test_train_batches_are_exactly_the_augmented_images(
    source: tuple[list[Row], Path], seed: int
) -> None:
    """Nothing but `augment`, with one pair of seeds per image, touches the decoded images."""
    rows, root = source

    images, labels = _collect(
        image_dataset(rows, root, "train", batch_size=5, seed=seed, size=32, augmented=True)
    )

    random = tf.data.Dataset.random(seed=seed, rerandomize_each_iteration=True)
    pairs = list(random.batch(2).take(24))
    plain = [decode(tf.io.read_file(str(root / rows[n].path)), 32) for n in labels]
    expected = [augment(image, pair) for image, pair in zip(plain, pairs, strict=True)]
    np.testing.assert_allclose(images, np.stack(expected), atol=1e-3)


@pytest.mark.parametrize("cache", [False, True])
def test_cache_keeps_the_files_of_the_first_epoch(
    source: tuple[list[Row], Path], cache: bool
) -> None:
    rows, root = source
    dataset = image_dataset(rows, root, "train", batch_size=8, seed=1, size=8, cache=cache)
    _collect(dataset)
    for row in rows[:24]:
        (root / row.path).unlink()

    if cache:
        assert len(_collect(dataset)[1]) == 24
    else:
        with pytest.raises(tf.errors.NotFoundError):
            _collect(dataset)


@pytest.mark.parametrize("cache", [False, True])
def test_same_seed_repeats_the_training_sequence(
    source: tuple[list[Row], Path], cache: bool
) -> None:
    rows, root = source

    def epochs(seed: int) -> list[tuple[np.ndarray, np.ndarray]]:
        dataset = image_dataset(
            rows, root, "train", batch_size=8, seed=seed, size=32, augmented=True, cache=cache
        )
        return [_collect(dataset) for _ in range(2)]

    first, again, other = epochs(7), epochs(7), epochs(8)

    for (images, labels), (same_images, same_labels) in zip(first, again, strict=True):
        np.testing.assert_array_equal(images, same_images)
        np.testing.assert_array_equal(labels, same_labels)
    assert first[0][1].tolist() != first[1][1].tolist()  # reshuffled each epoch
    assert first[0][1].tolist() != other[0][1].tolist()
    by_label = [{int(y): x for x, y in zip(*epoch, strict=True)} for epoch in first]
    changed = [not np.array_equal(by_label[0][n], by_label[1][n]) for n in range(24)]
    assert all(changed)  # augmented differently each epoch


def _augmented(image: np.ndarray, seeds: int = 60) -> list[np.ndarray]:
    tensor = tf.constant(image, tf.float32)
    return [augment(tensor, tf.constant([seed, 3], tf.int64)).numpy() for seed in range(seeds)]


def _draws(seeds: int = 60) -> np.ndarray:
    """The five independent values in [-1, 1) that each image of `_augmented` uses."""
    return np.stack(
        [tf.random.stateless_uniform([5], [seed, 3], -1.0, 1.0) for seed in range(seeds)]
    )


def test_augmentation_is_a_pure_function_of_the_seed() -> None:
    image = _noise(64, 64)

    for one, two in zip(_augmented(image, 5), _augmented(image, 5), strict=True):
        np.testing.assert_array_equal(one, two)


def test_augmentation_never_shifts_hue_or_saturation() -> None:
    """Every channel of every pixel goes through one affine map (brightness and contrast).

    A disc on a uniform background is not changed by flips and rotations away from its border, so
    the six values can be compared. A change of hue or saturation is not affine over them.
    """
    disc, background = np.array([150.0, 110.0, 70.0]), np.array([90.0, 120.0, 100.0])
    yy, xx = np.mgrid[:65, :65] - 32
    image = np.where((yy**2 + xx**2 < 15**2)[..., None], disc, background)
    before = np.concatenate([disc, background])
    slopes, shifts = [], []

    for output in _augmented(image):
        after = np.concatenate([output[32, 32], output[2, 32]])
        slope, shift = np.polyfit(before, after, 1)
        np.testing.assert_allclose(slope * before + shift, after, atol=1e-2)
        slopes.append(slope)
        mean = image.mean()
        shifts.append(slope * mean + shift - mean)

    assert abs(np.corrcoef(slopes, shifts)[0, 1]) < 0.5  # independent draws
    # Each limit is reached exactly, each one from its own draw.
    np.testing.assert_allclose(slopes, 1 + 0.1 * _draws()[:, 3], atol=1e-3)
    np.testing.assert_allclose(shifts, 25.5 * _draws()[:, 4], atol=0.05)
    # Contrast within 10% and brightness within 10% of 255, both directions reached.
    assert 0.9 - 1e-3 <= min(slopes) < 0.92 and 1.08 < max(slopes) <= 1.1 + 1e-3
    assert -25.6 <= min(shifts) < -20 and 20 < max(shifts) <= 25.6


def test_augmentation_flips_in_both_directions_and_rotates_up_to_15_degrees() -> None:
    # A bright dot to the right of and above the center: its place gives flips and rotation.
    size, radius = 101, 35.0
    angle = np.radians(30)
    place = np.array([50 - radius * np.sin(angle), 50 + radius * np.cos(angle)])
    yy, xx = np.mgrid[:size, :size]
    dot = np.exp(-((yy - place[0]) ** 2 + (xx - place[1]) ** 2) / 8)
    image = 60 + 120 * np.repeat(dot[..., None], 3, axis=2)
    seen: Counter[tuple[bool, bool]] = Counter()
    order, rotations = [], []

    for output in _augmented(image):
        weight = output[..., 0] - np.median(output)
        weight = np.where(weight > 20, weight, 0)
        y, x = (weight * yy).sum() / weight.sum() - 50, (weight * xx).sum() / weight.sum() - 50
        assert abs(np.hypot(y, x) - radius) < 1  # rotated around the center
        flips = (bool(x < 0), bool(y > 0))
        seen[flips] += 1
        order.append(flips)
        # One flip alone mirrors the direction in which the angle grows.
        direction = 1 if flips[0] == flips[1] else -1
        rotations.append(direction * (np.degrees(np.arctan2(abs(y), abs(x))) - 30))

    np.testing.assert_array_equal(order, _draws()[:, :2] < 0)
    np.testing.assert_allclose(rotations, 15 * _draws()[:, 2], atol=0.5)
    assert len(seen) == 4 and min(seen.values()) >= 6  # each flip in about half of the images
    assert -15.5 <= min(rotations) < -12 and 12 < max(rotations) <= 15.5


def test_augmentation_limits_are_those_of_the_adr() -> None:
    assert math.degrees(pipeline.MAX_ROTATION) == pytest.approx(15)
    limits = [pipeline.MAX_BRIGHTNESS, pipeline.MAX_CONTRAST]
    assert limits == pytest.approx([25.5, 0.1])


@pytest.mark.parametrize("degrees", [-15.0, 7.0, 15.0])
def test_rotation_is_bilinear_around_the_center_and_reflects_the_border(degrees: float) -> None:
    height, width, border = 31, 45, 20
    image = _noise(height, width).astype(np.float64)
    angle = np.radians(degrees)
    yy, xx = np.mgrid[:height, :width].astype(np.float64)
    center_y, center_x = (height - 1) / 2, (width - 1) / 2
    from_x = np.cos(angle) * (xx - center_x) - np.sin(angle) * (yy - center_y) + center_x + border
    from_y = np.sin(angle) * (xx - center_x) + np.cos(angle) * (yy - center_y) + center_y + border
    reflected = np.pad(image, ((border, border), (border, border), (0, 0)), "symmetric")
    left, top = np.floor(from_x).astype(int), np.floor(from_y).astype(int)
    right, down = (from_x - left)[..., None], (from_y - top)[..., None]
    expected = (
        reflected[top, left] * (1 - down) * (1 - right)
        + reflected[top, left + 1] * (1 - down) * right
        + reflected[top + 1, left] * down * (1 - right)
        + reflected[top + 1, left + 1] * down * right
    )

    rotated = pipeline._rotate(tf.constant(image, tf.float32), tf.constant(angle, tf.float32))

    np.testing.assert_allclose(rotated, expected, atol=0.05)


def test_augmentation_clips_and_fills_the_corners_by_reflection() -> None:
    for value in (0.0, 255.0):
        for output in _augmented(np.full((32, 32, 3), value), 20):
            assert output.min() >= 0 and output.max() <= 255
    for output in _augmented(np.full((32, 32, 3), 128.0), 20):
        assert np.ptp(output) < 1e-2  # no black corners


@pytest.mark.parametrize("value", [False, None, 1, "yes"])
def test_test_split_is_refused_without_the_explicit_flag(
    source: tuple[list[Row], Path], value: Any
) -> None:
    rows, root = source

    with pytest.raises(PipelineError, match="Gate 8"):
        image_dataset(rows, root, "test", batch_size=2, seed=1, final_evaluation=value)
    with pytest.raises(PipelineError, match="Gate 8"):
        image_dataset(rows, root, "test", batch_size=2, seed=1)


def test_test_split_is_available_for_the_final_evaluation(
    source: tuple[list[Row], Path],
) -> None:
    rows, root = source
    for row in rows:
        if row.split == "test":  # synthetic images only
            tf.io.write_file(str(root / row.path), tf.io.encode_png(_noise(8, 8, 4)))

    dataset = image_dataset(rows, root, "test", batch_size=2, seed=1, final_evaluation=True)

    images, labels = _collect(dataset)
    again, _ = _collect(dataset)

    assert labels.tolist() == [0, 1, 2] and images.shape == (3, 224, 224, 3)
    plain = [decode(tf.io.read_file(str(root / r.path))) for r in rows if r.split == "test"]
    np.testing.assert_array_equal(images, np.stack(plain))  # never augmented
    np.testing.assert_array_equal(images, again)


@pytest.mark.parametrize(
    ("split", "options", "message"),
    [
        ("excluded", {}, "unknown split"),
        ("dev", {}, "unknown split"),
        ("val", {"augmented": True}, "train split only"),
        ("test", {"augmented": True, "final_evaluation": True}, "train split only"),
        ("train", {"final_evaluation": True}, "test split only"),
        ("val", {"final_evaluation": True}, "test split only"),
        ("val", {"batch_size": 0}, "positive"),
        ("val", {"size": 0}, "positive"),
    ],
)
def test_invalid_requests_are_refused(
    source: tuple[list[Row], Path], split: str, options: dict[str, Any], message: str
) -> None:
    rows, root = source

    with pytest.raises(PipelineError, match=message):
        image_dataset(rows, root, split, **{"batch_size": 2, "seed": 1, **options})


def test_empty_split_and_missing_file_fail(source: tuple[list[Row], Path]) -> None:
    rows, root = source

    with pytest.raises(PipelineError, match="no images"):
        image_dataset(rows[:24], root, "val", batch_size=2, seed=1)
    (root / rows[25].path).unlink()
    with pytest.raises(tf.errors.NotFoundError):
        _collect(image_dataset(rows, root, "val", batch_size=2, seed=1))


def test_load_split_verifies_the_recorded_hash(tmp_path: Path) -> None:
    path = tmp_path / "split.csv"
    record = tmp_path / "split.csv.sha256"

    def save(rows: list[Row]) -> None:
        with path.open("w", encoding="utf-8", newline="") as stream:
            write_csv(rows, stream)
        record.write_text(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  split.csv\n")

    rows = [Row("a", "A", 0, "L", "mapped", "train", "s"), Row("b", "A", 0, "M", "x", "val", "t")]
    save(rows)
    assert pipeline.load_split(path) == rows

    save([rows[0], rows[1]._replace(leaf_id="L")])  # consistent hash, broken split
    with pytest.raises(SplitError, match="leaf_id"):
        pipeline.load_split(path)

    save(rows)
    record.write_text(record.read_text().replace("split.csv", "other.csv"))
    with pytest.raises(PipelineError, match="sha256"):
        pipeline.load_split(path)

    save(rows)
    path.write_text(path.read_text().replace("val", "train"))
    with pytest.raises(PipelineError, match="sha256"):
        pipeline.load_split(path)
