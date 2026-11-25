"""Typed description of one experiment, loaded from YAML by `load_config` (T-022, ADR-0006).

Numbers in scientific notation need a dot and a sign in YAML 1.1 (`1.0e-3`): `1e-3` is a string
there and is refused.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

from deeplearning_redes_neurais.data_manifest import Sha256
from deeplearning_redes_neurais.pipeline import IMAGE_SIZE, PipelineError, load_split
from deeplearning_redes_neurais.runs import Category, Group
from deeplearning_redes_neurais.splits import TRAIN, Row

Fraction = Annotated[FiniteFloat, Field(ge=0, lt=1)]
LearningRate = Annotated[FiniteFloat, Field(gt=0, le=1)]
Penalty = Annotated[FiniteFloat, Field(ge=0, le=1)]

# What each phase trains, in the only order the phases may follow.
Trainable = Literal["head", "conv5", "all"]
_PHASE_ORDER = {"head": 0, "conv5": 1, "all": 2}


class _Strict(BaseModel):
    """Refuse unknown fields and implicit type conversions."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class ScratchModel(_Strict):
    """Model A: `blocks` x [Conv3x3, BN, ReLU] x2 + MaxPool, GAP, Dense, Dropout, softmax."""

    architecture: Literal["CNN_FROM_SCRATCH"]
    blocks: Annotated[int, Field(ge=1, le=5)]
    dense_units: Annotated[int, Field(ge=8, le=2048)]
    activation: Literal["relu", "elu", "gelu"]
    dropout: Fraction
    l2: Penalty


class TransferModel(_Strict):
    """Model B: ResNet50 with ImageNet weights, GAP, Dropout and softmax."""

    architecture: Literal["RESNET50"]
    dropout: Fraction


class Optimizer(_Strict):
    name: Literal["adam", "adamw", "rmsprop", "sgd"]
    momentum: Fraction | None = None
    weight_decay: Penalty | None = None

    @model_validator(mode="after")
    def _only_its_own_options(self) -> Self:
        if (self.momentum is not None) != (self.name == "sgd"):
            raise ValueError("momentum is required by sgd and refused by the others")
        if (self.weight_decay is not None) != (self.name == "adamw"):
            raise ValueError("weight_decay is required by adamw and refused by the others")
        return self


class Loss(_Strict):
    name: Literal["cross_entropy", "focal"]
    class_weights: bool
    label_smoothing: Fraction
    focal_gamma: Annotated[FiniteFloat, Field(gt=0, le=10)] | None = None

    @model_validator(mode="after")
    def _only_its_own_options(self) -> Self:
        if (self.focal_gamma is not None) != (self.name == "focal"):
            raise ValueError("focal_gamma is required by focal and refused by cross_entropy")
        return self


class Phase(_Strict):
    trainable: Trainable
    max_epochs: Annotated[int, Field(ge=1, le=100)]
    learning_rate: LearningRate


class Training(_Strict):
    batch_size: Annotated[int, Field(ge=1, le=256)]
    image_size: Annotated[int, Field(ge=32, le=IMAGE_SIZE)]
    augmentation: bool
    # Epochs without a better validation loss before a phase stops.
    patience: Annotated[int, Field(ge=1, le=100)]
    # Share of the train split, in whole leaves per class (ADR-0006, sample and projection).
    train_fraction: Annotated[FiniteFloat, Field(gt=0, le=1)]
    phases: Annotated[list[Phase], Field(min_length=1, max_length=3)]


class ExperimentConfig(_Strict):
    """One run. Every value that changes the result is here and none has a hidden default."""

    category: Category
    group: Group
    seed: Annotated[int, Field(ge=0, lt=2**31)]
    split_sha256: Sha256
    model: Annotated[ScratchModel | TransferModel, Field(discriminator="architecture")]
    optimizer: Optimizer
    loss: Loss
    training: Training

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        phases = [phase.trainable for phase in self.training.phases]
        if isinstance(self.model, ScratchModel):
            if phases != ["all"]:
                raise ValueError("a model from scratch has one phase that trains everything")
        else:
            order = [_PHASE_ORDER[phase] for phase in phases]
            if phases[0] != "head" or order != sorted(set(order)):
                raise ValueError("RESNET50 phases start at head and only unfreeze more layers")
        if (self.category == "FINAL") != (self.group == "FINAL"):
            raise ValueError("category FINAL and group FINAL go together")
        if self.category == "FINAL" and self.training.train_fraction != 1:
            raise ValueError("a FINAL run trains on the whole train split")
        # Reducing the resolution of results is a Gate 7 decision (ADR-0006).
        if self.category != "PRELIMINARY" and self.training.image_size != IMAGE_SIZE:
            raise ValueError(f"results are trained at {IMAGE_SIZE} pixels")
        return self


def load_experiment_split(config: ExperimentConfig, path: Path) -> list[Row]:
    """Read the split, refusing one that is not the split named by the configuration.

    Must run before any training: it is what ties a result to the versioned split.
    """
    rows = load_split(path)
    recorded = path.with_name(f"{path.name}.sha256").read_text("utf-8").split()[0]
    if recorded != config.split_sha256:
        raise PipelineError(f"{path} is not the split of this configuration")
    return rows


def train_subset(rows: Sequence[Row], fraction: float, seed: int) -> list[Row]:
    """The train rows of whole leaves, about `fraction` of each class, drawn with `seed`.

    Each class takes leaves in its drawn order until it reaches the fraction (at least one
    leaf), so a leaf is never split (RNF-01) and, with one seed, a smaller fraction is part of
    any larger one. Validation and test rows are not returned.
    """
    if not 0 < fraction <= 1:
        raise PipelineError(f"the train fraction must be in (0, 1], not {fraction}")
    leaves: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if row.split == TRAIN:
            leaves[row.class_name][row.leaf_id] += 1
    kept: set[tuple[str, str]] = set()
    for class_name, sizes in leaves.items():
        total, taken = sum(sizes.values()), 0
        drawn = sorted(
            sizes,
            key=lambda leaf: hashlib.sha256(f"{seed}\0{class_name}\0{leaf}".encode()).hexdigest(),
        )
        for leaf in drawn:
            if taken >= fraction * total:
                break
            kept.add((class_name, leaf))
            taken += sizes[leaf]
    return [row for row in rows if row.split == TRAIN and (row.class_name, row.leaf_id) in kept]
