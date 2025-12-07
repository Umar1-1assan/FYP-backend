def preprocess_single_image(image_path, target_size=(128, 128)):
    """
    Preprocess a single image for inference.
    Matches the preprocessing done during training.

    Args:
        image_path: Path to the image file
        target_size: Target size (64, 64)

    Returns:
        Preprocessed image as numpy array [0, 1] normalized
    """
    try:
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            # Try PIL as fallback
            img = Image.open(image_path)
            img = np.array(img)
            if len(img.shape) == 2:  # Grayscale
                img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            elif img.shape[2] == 4:  # RGBA
                img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)

        # Resize to target size
        img_resized = cv2.resize(img, target_size, interpolation=cv2.INTER_AREA)

        # Normalize to [0, 1]
        img_normalized = img_resized.astype(np.float32) / 255.0

        return img_normalized
    except Exception as e:
        print(f"Error loading image: {e}")
        return None

print("Preprocessing function defined.")
print("=" * 60)
print("Usage:")
print("  1. Upload your image to Google Drive")
print("  2. Update 'image_path' below with the full path")
print("  3. Run the cell to get predictions")
print("=" * 60)

# Example inference on a test image
print("\nPerforming inference on a test image from the test set...")
print("=" * 60)

# Select a random test image
test_idx = np.random.randint(0, len(X_test))
test_img = X_test[test_idx]
true_label = y_test[test_idx]
true_label_name = "Leaf" if true_label == 0 else "Non-Leaf"

# Make prediction
prediction = model.predict(np.expand_dims(test_img, axis=0), verbose=0)
pred_label = int(prediction[0, 0] > 0.5)
pred_label_name = "Leaf" if pred_label == 0 else "Non-Leaf"
confidence = prediction[0, 0] if pred_label == 1 else 1 - prediction[0, 0]

# Visualize
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Original image
img_display = (test_img * 255).astype(np.uint8)
axes[0].imshow(img_display)
axes[0].set_title(f'Test Image (from test set)', fontsize=12, fontweight='bold')
axes[0].axis('off')

# Prediction info
axes[1].axis('off')
info_text = f"""
MODEL PREDICTION RESULT
{'='*40}

True Label:        {true_label_name}
Predicted Label:   {pred_label_name}
Confidence:        {confidence*100:.2f}%

Correct: {'✓' if true_label == pred_label else '✗'}

Classification:
  - Leaf (Class 0): 0 if prediction < 0.5
  - Non-Leaf (Class 1): 1 if prediction ≥ 0.5

Raw Model Output:  {prediction[0, 0]:.4f}
"""
axes[1].text(0.1, 0.5, info_text, fontsize=11, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

plt.tight_layout()
plt.savefig(os.path.join(results_path, '05_sample_inference.png'), dpi=300, bbox_inches='tight')
plt.show()

print("✓ Sample inference completed!")
