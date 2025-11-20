import os
import zipfile
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout
import warnings

# --- Configuration ---
DATA_DIR = "brain-tumor-data"
MODEL_SAVE_PATH = "brain_tumor_model.h5"
IMAGE_SIZE = (150, 150)
BATCH_SIZE = 42
EPOCHS = 60

def setup_dataset():
    """
    Checks for the dataset locally. If not found, it attempts to download and extract it from Kaggle.
    """
    # --- FIX: Check for the data directory first ---
    if os.path.exists(DATA_DIR) and os.path.isdir(DATA_DIR):
        print(f"✅ Found local dataset at '{DATA_DIR}'. Skipping download.")
        return True

    print(f"📂 Local dataset not found. Attempting to download from Kaggle...")
    
    # --- Kaggle download logic (will only run if the folder is missing) ---
    try:
        import kaggle
        print("🔑 Authenticating with Kaggle...")
        # This will raise an error if kaggle.json is not found
        kaggle.api.authenticate()
        
        print("Downloading dataset from Kaggle (this may take a moment)...")
        kaggle.api.dataset_download_files(
            "masoudnickparvar/brain-tumor-mri-dataset",
            path=DATA_DIR,
            unzip=False  # We will unzip manually
        )

        zip_path = os.path.join(DATA_DIR, "brain-tumor-mri-dataset.zip")
        print(f"Extracting {zip_path}...")
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(DATA_DIR)
        
        # Clean up the zip file after extraction
        os.remove(zip_path)
        print("✅ Dataset downloaded and extracted successfully.")
        return True

    except ImportError:
        print("❌ Kaggle library not found. Please run 'pip install kaggle'.")
        return False
    except Exception as e:
        print(f"❌ An error occurred with the Kaggle API: {e}")
        print("💡 Please ensure your 'kaggle.json' is set up correctly if you need to download the data.")
        return False

def train_model():
    """
    Trains the CNN model on the brain tumor dataset.
    """
    # Suppress Protobuf warnings from TensorFlow
    warnings.filterwarnings("ignore", category=UserWarning, module='google.protobuf')
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2' # Suppress TensorFlow info/warning messages

    if not setup_dataset():
        print("🛑 Halting execution because the dataset is not available.")
        return
        
    print("\n🧠 Starting model training process...")

    # --- Data Augmentation and Preprocessing ---
    # For the training set, we apply augmentations to improve model robustness.
    train_datagen = ImageDataGenerator(
        rescale=1.0 / 255.0,
        rotation_range=20,
        width_shift_range=0.2,
        height_shift_range=0.2,
        shear_range=0.2,
        zoom_range=0.2,
        horizontal_flip=True,
        fill_mode="nearest",
    )

    # For the testing set, we only rescale the pixel values.
    test_datagen = ImageDataGenerator(rescale=1.0 / 255.0)

    # --- Data Generators ---
    train_generator = train_datagen.flow_from_directory(
        os.path.join(DATA_DIR, "Training"),
        target_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        class_mode="categorical", # For multi-class classification
    )

    test_generator = test_datagen.flow_from_directory(
        os.path.join(DATA_DIR, "Testing"),
        target_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        class_mode="categorical",
        shuffle=False # Keep order for evaluation
    )
    
    # Get class names
    class_indices = train_generator.class_indices
    class_names = sorted(class_indices, key=class_indices.get)
    print(f"Found classes: {class_names}")

    # --- Build the CNN Model ---
    model = Sequential([
        # First convolutional block
        Conv2D(32, (3, 3), activation="relu", input_shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3)),
        MaxPooling2D((2, 2)),
        
        # Second convolutional block
        Conv2D(64, (3, 3), activation="relu"),
        MaxPooling2D((2, 2)),
        
        # Third convolutional block
        Conv2D(128, (3, 3), activation="relu"),
        MaxPooling2D((2, 2)),

        # Flatten the feature maps
        Flatten(),
        
        # Fully connected layers
        Dense(512, activation="relu"),
        Dropout(0.5), # Dropout for regularization
        Dense(len(class_names), activation="softmax") # Output layer for multi-class classification
    ])
    
    model.summary()

    # --- Compile the Model ---
    model.compile(
        optimizer="adam",
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )

    # --- Train the Model ---
    print("\n🚀 Training the model...")
    history = model.fit(
        train_generator,
        steps_per_epoch=train_generator.samples // BATCH_SIZE,
        epochs=EPOCHS,
        validation_data=test_generator,
        validation_steps=test_generator.samples // BATCH_SIZE,
    )

    # --- Save the Trained Model ---
    print(f"\n💾 Saving trained model to {MODEL_SAVE_PATH}...")
    model.save(MODEL_SAVE_PATH)
    print("✅ Model saved successfully!")


if __name__ == "__main__":
    train_model()

