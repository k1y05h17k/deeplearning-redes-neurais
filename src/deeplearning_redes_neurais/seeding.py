"""Seed Python, NumPy and TensorFlow random number generators."""


def set_seed(seed: int) -> None:
    """Seed every generator Keras uses, without forcing deterministic kernels.

    Limits (ENG-EXP-003): runs are repeatable on the same device and versions, but GPU kernels
    (e.g. convolution backward passes on ROCm) may still differ between runs, and CPU and GPU
    results differ. `tf.config.experimental.enable_op_determinism()` is not enabled because it
    slows training and some ops have no deterministic implementation.
    """
    import keras

    keras.utils.set_random_seed(seed)
