
"""
DSPy Optimizer to find the best prompt for WHOLE CATALOG page grouping.
"""
import dspy
import os
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- DSPy Signatures ---
class CatalogGrouperSignature(dspy.Signature):
    """
    Analyzes the entire catalog's ASCII content to group pages by the required JSON template type.
    """
    catalog_content = dspy.InputField(desc="The full ASCII content of an entire technical catalog.")
    template_groups = dspy.OutputField(
        desc="A JSON object grouping page numbers by the required template type (e.g., StandardProductPage, Special_TableOfContents)."
    )

# --- Main Optimization Logic ---
def main():
    """
    Main function to run the DSPy optimization process for whole-catalog grouping.
    """
    logger.info("🚀 Starting DSPy WHOLE CATALOG GROUPING Optimization...")

    # 1. Configure DSPy LM
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.error("❌ GOOGLE_API_KEY environment variable not set.")
        return

    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=8192,  # Increased for larger output
        temperature=0.1
    )
    dspy.settings.configure(lm=gemini_pro)
    logger.info("✅ DSPy LM configured with gemini/gemini-2.5-pro.")

    # 2. Load ASCII data for the training example
    ascii_file_path = "test_data/winstar_test_catalog_ascii.txt"
    try:
        with open(ascii_file_path, 'r', encoding='utf-8') as f:
            full_ascii_text = f.read()
        logger.info(f"✅ Loaded ASCII data from {ascii_file_path}")
    except FileNotFoundError:
        logger.error(f"❌ ASCII file not found at {ascii_file_path}")
        return

    # 3. Create the "Golden" Training Example
    logger.info("📋 Creating the single 'golden' training example...")

    # This is the hand-crafted, "perfect" output we want the optimizer to learn to replicate.
    golden_template_groups = {
      "template_groups": {
        "Special_Reference_CoatingInfo": {
          "description": "Reference page with a table of information about material coatings.",
          "pages": [13]
        },
        "Special_Reference_Iconography": {
          "description": "Reference page explaining the meaning of icons used in the catalog.",
          "pages": [14]
        },
        "StandardProductPage_WithCuttingData": {
          "description": "Standard product pages that include a primary product table and a secondary cutting data table.",
          "pages": [62, 65, 66, 67, 68, 69, 70, 71, 72, 74]
        },
        "StandardProductPage_NoCuttingData": {
          "description": "Product pages that have a main product table but are missing the detailed cutting data table at the bottom.",
          "pages": [63, 64]
        },
        "Special_SelectionGuide": {
          "description": "A high-level table for selecting tool series, not a detailed product list with part numbers.",
          "pages": [73]
        }
      }
    }
    
    # The entire catalog content is the input, and the perfect JSON is the output.
    train_example = dspy.Example(
        catalog_content=full_ascii_text,
        template_groups=json.dumps(golden_template_groups, indent=2)
    ).with_inputs("catalog_content")

    trainset = [train_example]
    logger.info("✅ Created training set with 1 golden example.")

    # 4. Define the Metric
    # For a complex JSON output, exact match is too strict. We'll just rely on the optimizer's ability to learn.
    # For a real scenario, a more complex JSON comparison metric would be needed.
    def validation_logic(gold, pred, trace=None):
        # A simple check to see if the prediction is valid JSON
        try:
            pred_json = json.loads(pred.template_groups)
            # Check if the top-level key is present
            return "template_groups" in pred_json
        except (json.JSONDecodeError, AttributeError):
            return False

    # 5. Set up the Optimizer
    # BootstrapFewShot is ideal here. Even with one example, it will frame it as a powerful few-shot demonstration.
    optimizer = dspy.BootstrapFewShot(metric=validation_logic, max_bootstrapped_demos=1)
    logger.info("🛠️  Instantiated BootstrapFewShot optimizer.")

    # 6. Compile and Optimize
    logger.info("⏳ Compiling and optimizing... (This may take a few minutes for the large input)")
    
    # The module we want to optimize is a simple Predict call with our new signature
    student_model = dspy.Predict(CatalogGrouperSignature)
    
    compiled_grouper = optimizer.compile(student=student_model, trainset=trainset)
    
    logger.info("✅ Compilation complete!")

    # 7. Show the components of the optimized prompt
    print("\n" + "="*50)
    print("🔍 RECONSTRUCTED PROMPT COMPONENTS:")
    print("="*50)

    # The compiled module is the student model with added few-shot examples (demos)
    predictor = compiled_grouper

    # 1. Print the base instructions from the signature
    print("\n--- 1. Base Instructions (from Signature) ---\n")
    print(predictor.signature.instructions)

    # 2. Print the few-shot examples chosen by the optimizer
    print("\n--- 2. Few-Shot Examples (Demos) ---\n")
    if predictor.demos:
        for i, demo in enumerate(predictor.demos):
            print(f"--- DEMO {i+1} ---")
            # The input is the full catalog, so we just show a confirmation
            print(f"Given Catalog Content: [Full ASCII text of the catalog]")
            print(f"Predicted Template Groups (JSON):\n{demo.template_groups}")
            print("\n")
    else:
        print("No few-shot examples found in the predictor.")

    print("="*50 + "\n")

    # 8. Evaluate the compiled grouper
    logger.info("🧪 Evaluating the compiled grouper on the same content to see the result...")
    
    prediction = compiled_grouper(catalog_content=full_ascii_text)
    
    print("\n" + "="*50)
    print("🤖 PREDICTED TEMPLATE GROUPS:")
    print("="*50)
    # Pretty-print the JSON output
    try:
        predicted_json = json.loads(prediction.template_groups)
        print(json.dumps(predicted_json, indent=2))
    except (json.JSONDecodeError, AttributeError):
        print("Error: The model did not return valid JSON.")
        print("Raw output:", prediction.template_groups)
    print("="*50 + "\n")

    logger.info("🎉 DSPy optimization process finished successfully!")


if __name__ == "__main__":
    main()
