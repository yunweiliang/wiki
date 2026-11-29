from datasets import load_dataset

ds = load_dataset(
     "google-research-datasets/natural_questions",
    data_files="default/train-00000-of-00287.parquet",
    split="train",
)

print(len(ds))