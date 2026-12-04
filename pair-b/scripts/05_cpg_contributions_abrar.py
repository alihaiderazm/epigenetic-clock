from pathlib import Path
import pandas as pd


# Project root directory
ROOT = Path(__file__).resolve().parents[1]

# Data directories
PROC = ROOT / "data" / "processed"
WEIGHTS = ROOT / "data" / "clock_weights"


# Load CpG methylation (beta) values
betas = pd.read_csv(
    PROC / "clock_cpg_betas.csv",
    index_col="cpg"
)

print("Beta matrix shape:", betas.shape)
print(betas.head())

# Load Horvath clock weights
horvath_weights = pd.read_csv(
    WEIGHTS / "Horvath1.csv"
)

# Load Hannum clock weights
hannum_weights = pd.read_csv(
    WEIGHTS / "Hannum.csv"
)

# Inspect the weight files
print("\nHorvath weights:")
print(horvath_weights.head())
print(horvath_weights.columns)

print("\nHannum weights:")
print(hannum_weights.head())
print(hannum_weights.columns)

# Extract CpG names from beta matrix
beta_cpgs = set(betas.index)

# Extract CpG names from weight files
horvath_cpgs = set(horvath_weights["CpGmarker"])
hannum_cpgs = set(hannum_weights["CpGmarker"])

# Find matching CpGs
horvath_matches = beta_cpgs.intersection(horvath_cpgs)
hannum_matches = beta_cpgs.intersection(hannum_cpgs)

# Print matching results
print("\n--- CpG Matching Results ---")

print("CpGs in beta matrix:", len(beta_cpgs))

print("Horvath CpGs:", len(horvath_cpgs))
print("Horvath matching CpGs:", len(horvath_matches))
print("Horvath missing CpGs:", len(horvath_cpgs - beta_cpgs))

print("\nHannum CpGs:", len(hannum_cpgs))
print("Hannum matching CpGs:", len(hannum_matches))
print("Hannum missing CpGs:", len(hannum_cpgs - beta_cpgs))


# Select the first person in our dataset
sample_id = betas.columns[0]

print("\nSelected sample:", sample_id)


# Calculate Horvath contributions
horvath_weight_series = horvath_weights.set_index("CpGmarker")[
    "CoefficientTraining"
]

horvath_beta_values = betas[sample_id].reindex(
    horvath_weight_series.index
)

horvath_contributions = (
    horvath_beta_values * horvath_weight_series
)


# Calculate Hannum contributions
hannum_weight_series = hannum_weights.set_index("CpGmarker")[
    "CoefficientTraining"
]

hannum_beta_values = betas[sample_id].reindex(
    hannum_weight_series.index
)

hannum_contributions = (
    hannum_beta_values * hannum_weight_series
)


# Display first five contributions
print("\nHorvath contributions:")
print(horvath_contributions.head())

print("\nHannum contributions:")
print(hannum_contributions.head())


# Display total contributions
print("\nTotal Horvath contribution:", horvath_contributions.sum())
print("Total Hannum contribution:", hannum_contributions.sum())

# Verify contributions against Phase I predictions

import math

predictions = pd.read_csv(PROC / "clock_predictions.csv")

# Find the selected person's Phase I prediction
person = predictions.loc[
    predictions["sample_id"] == sample_id
].iloc[0]

# Horvath transformation
HORVATH_INTERCEPT = 0.695507258

horvath_score = HORVATH_INTERCEPT + horvath_contributions.sum()

if horvath_score < 0:
    horvath_calculated_age = 21 * math.exp(horvath_score) - 1
else:
    horvath_calculated_age = 21 * horvath_score + 20

# Hannum prediction
hannum_calculated_age = hannum_contributions.sum()

print("\n--- Phase I Verification ---")

print("Real age:", person["age"])

print("Horvath calculated:", horvath_calculated_age)
print("Horvath Phase I:", person["horvath_pred"])

print("Hannum calculated:", hannum_calculated_age)
print("Hannum Phase I:", person["hannum_pred"])


# Calculate contributions for all people

all_contributions = []

for clock_name, weights in [
    ("Horvath", horvath_weight_series),
    ("Hannum", hannum_weight_series)
]:

    for sample in betas.columns:

        # Get beta values in the same order as weights
        beta_values = betas[sample].reindex(weights.index)

        # Calculate individual CpG contributions
        contributions = beta_values * weights

        # Create a table
        result = pd.DataFrame({
            "sample_id": sample,
            "clock": clock_name,
            "CpG": weights.index,
            "beta": beta_values.values,
            "weight": weights.values,
            "contribution": contributions.values
        })

        all_contributions.append(result)


# Combine all results
contribution_df = pd.concat(
    all_contributions,
    ignore_index=True
)


# Save results
output_file = PROC / "phase2_contributions.csv"

contribution_df.to_csv(output_file, index=False)

print("\n--- Phase 2 Contribution Results ---")
print("Total rows:", len(contribution_df))
print("Total samples:", contribution_df["sample_id"].nunique())
print("Clocks:", contribution_df["clock"].unique())
print("Saved to:", output_file)
print(contribution_df.head())

# Load the saved contribution data
contributions = pd.read_csv(PROC / "phase2_contributions.csv")

# Select one person and the Horvath clock
sample_id = "GSM989827"

person_contributions = contributions[
    (contributions["sample_id"] == sample_id) &
    (contributions["clock"] == "Horvath")
]

# Ten strongest positive contributions
top_positive = person_contributions.sort_values(
    "contribution", ascending=False
).head(10)

# Ten strongest negative contributions
top_negative = person_contributions.sort_values(
    "contribution", ascending=True
).head(10)

print("\n--- Top 10 Positive CpG Contributions ---")
print(top_positive[["CpG", "beta", "weight", "contribution"]].to_string(index=False))

print("\n--- Top 10 Negative CpG Contributions ---")
print(top_negative[["CpG", "beta", "weight", "contribution"]].to_string(index=False))


import matplotlib.pyplot as plt

# Select Horvath contributions for our example person
sample_data = contribution_df[
    (contribution_df["sample_id"] == "GSM989827") &
    (contribution_df["clock"] == "Horvath")
]

# Find the 10 strongest positive and negative contributions
top_positive = sample_data.nlargest(10, "contribution")
top_negative = sample_data.nsmallest(10, "contribution")

# Combine the two groups
top_cpgs = pd.concat([top_positive, top_negative])

# Sort for a clearer horizontal chart
top_cpgs = top_cpgs.sort_values("contribution")

# Assign a different colour to positive and negative values
colors = [
    "steelblue" if value > 0 else "tomato"
    for value in top_cpgs["contribution"]
]

# Create the chart
plt.figure(figsize=(11, 8))
plt.barh(
    top_cpgs["CpG"],
    top_cpgs["contribution"],
    color=colors
)

plt.axvline(0, color="black", linewidth=0.8)
plt.xlabel("Contribution (internal Horvath score)")
plt.ylabel("CpG site")
plt.title("Top 10 Positive and Negative CpG Contributions\nHorvath Clock - GSM989827")
plt.tight_layout()

# Save the chart
FIGURES = ROOT / "figures"
FIGURES.mkdir(exist_ok=True)

chart_path = FIGURES / "phase2_horvath_contributions.png"
plt.savefig(chart_path, dpi=300)
plt.show()

print("Chart saved to:", chart_path)



# Select Hannum contributions for the same person
hannum_sample_data = contribution_df[
    (contribution_df["sample_id"] == "GSM989827") &
    (contribution_df["clock"] == "Hannum")
]

# Select 10 strongest positive and negative contributions
hannum_positive = hannum_sample_data.nlargest(10, "contribution")
hannum_negative = hannum_sample_data.nsmallest(10, "contribution")

hannum_top = pd.concat([hannum_positive, hannum_negative])
hannum_top = hannum_top.sort_values("contribution")

# Assign colours
hannum_colors = [
    "steelblue" if value > 0 else "tomato"
    for value in hannum_top["contribution"]
]

# Create chart
plt.figure(figsize=(11, 8))

plt.barh(
    hannum_top["CpG"],
    hannum_top["contribution"],
    color=hannum_colors
)

plt.axvline(0, color="black", linewidth=0.8)
plt.xlabel("Contribution (years)")
plt.ylabel("CpG site")
plt.title("Top 10 Positive and Negative CpG Contributions\nHannum Clock - GSM989827")

plt.tight_layout()

hannum_chart_path = FIGURES / "phase2_hannum_contributions.png"
plt.savefig(hannum_chart_path, dpi=300)
plt.show()

print("Hannum chart saved to:", hannum_chart_path)
