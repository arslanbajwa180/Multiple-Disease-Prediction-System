
from pathlib import Path
import tensorflow as tf
import numpy as np

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "datasets" / "pneumonia" / "chest_xray"
MODEL_DIR = PROJECT_DIR / "models"
MODEL_PATH = MODEL_DIR / "pneumonia_model.keras"

# Training settings
IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32
SEED = 42
EPOCHS = 10

def main():
    if not (DATA_DIR / "train").is_dir():
        raise FileNotFoundError(
            f"Training folder not found: {DATA_DIR / 'train'}"
        )

    if not (DATA_DIR / "test").is_dir():
        raise FileNotFoundError(
            f"Test folder not found: {DATA_DIR / 'test'}"
        )

    # Create training and validation sets from train folder.
    # Original test folder remains separate and untouched.
    train_ds = tf.keras.utils.image_dataset_from_directory(
        DATA_DIR / "train",
        validation_split=0.2,
        subset="training",
        seed=SEED,
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        label_mode="binary",
    )

    val_ds = tf.keras.utils.image_dataset_from_directory(
        DATA_DIR / "train",
        validation_split=0.2,
        subset="validation",
        seed=SEED,
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        label_mode="binary",
    )

    class_names = train_ds.class_names
    print("Classes:", class_names)

    if class_names != ["NORMAL", "PNEUMONIA"]:
        raise ValueError(f"Unexpected class order: {class_names}")

    # Improve data-loading performance
    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(buffer_size=autotune)
    val_ds = val_ds.prefetch(buffer_size=autotune)

    # CNN model using transfer learning
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(*IMAGE_SIZE, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=(*IMAGE_SIZE, 3))
    x = tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1)(inputs)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.3)(x)
    outputs = tf.keras.layers.Dense(1, activation="sigmoid")(x)

    model = tf.keras.Model(inputs, outputs)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss="binary_crossentropy",
        metrics=["accuracy", tf.keras.metrics.AUC(name="auc")],
    )

    model.summary()

    # Calculate class weights to address class imbalance
    class_counts = np.zeros(2, dtype=np.int64)

    for _, labels in train_ds:
        class_counts += np.bincount(
            labels.numpy().ravel().astype(int),
            minlength=2
        )

    total = class_counts.sum()
    class_weights = {
        0: total / (2 * class_counts[0]),
        1: total / (2 * class_counts[1]),
    }

    print("Training class counts:", class_counts)
    print("Class weights:", class_weights)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True,
        ),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(MODEL_PATH),
            monitor="val_loss",
            save_best_only=True,
        ),
    ]

    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=EPOCHS,
        callbacks=callbacks,
        class_weight=class_weights,
    )

    print(f"\nModel saved to: {MODEL_PATH}")
    print("Training complete.")

if __name__ == "__main__":
    main()
