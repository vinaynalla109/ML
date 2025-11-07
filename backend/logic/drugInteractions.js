// backend/logic/drugInteractions.js

export function checkDrugInteractions(disease, medications) {
  const interactions = [];

  const meds = medications.map((m) => m.toLowerCase());

  const has = (keyword) => meds.some((m) => m.includes(keyword));

  // --- Cross-disease interactions ---
  if (disease === "heartfailure" && has("nsaid")) {
    interactions.push("NSAIDs can cause sodium retention and worsen heart failure.");
  }
  if (disease === "diabetes" && has("beta-blocker")) {
    interactions.push("Beta-blockers may mask hypoglycemia symptoms in diabetics.");
  }
  if (disease === "copd" && has("nonselective beta-blocker")) {
    interactions.push("Nonselective beta-blockers may worsen bronchospasm in COPD.");
  }

  // --- Drug–drug interactions ---
  if (has("ace inhibitor") && has("mra")) {
    interactions.push("ACE inhibitor + MRA: Monitor potassium (risk of hyperkalemia).");
  }
  if (has("metformin") && has("contrast dye")) {
    interactions.push("Metformin + contrast dye: risk of lactic acidosis; withhold before imaging.");
  }
  if (has("sglt2 inhibitor") && has("diuretic")) {
    interactions.push("SGLT2 inhibitor + diuretic: risk of dehydration or hypotension.");
  }

  // --- No interactions ---
  if (interactions.length === 0) {
    interactions.push("✅ No significant drug interactions detected for current therapy.");
  }

  return interactions;
}
