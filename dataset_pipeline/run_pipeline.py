import sys
from dataset_pipeline.download import run_download_pipeline
from dataset_pipeline.preprocess import run_preprocessing_pipeline
from dataset_pipeline.validate import run_validation
from dataset_pipeline.statistics import run_statistics

def execute_full_pipeline():
    print("====================================================")
    print("      INDIC TEXT NORMALIZATION DATASET PIPELINE     ")
    print("====================================================\n")
    
    try:
        # Step 1: Download
        run_download_pipeline()
        print("\n----------------------------------------------------")
        
        # Step 2: Preprocess
        run_preprocessing_pipeline()
        print("\n----------------------------------------------------")
        
        # Step 3: Validate
        run_validation()
        print("\n----------------------------------------------------")
        
        # Step 4: Statistics
        run_statistics()
        print("\n====================================================")
        print("    PIPELINE EXECUTED SUCCESSFULLY WITHOUT ERRORS   ")
        print("====================================================")
    except Exception as e:
        print(f"\nPipeline execution failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    execute_full_pipeline()
