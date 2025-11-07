export function getMedicationTherapy(disease, riskCategory) {
  const therapyPlans = {
    diabetes: [
      "Metformin (first-line, if eGFR ≥ 45)",
      "SGLT2 inhibitor (dapagliflozin, empagliflozin)",
      "DPP-4 inhibitor if poor glycemic control",
      "Insulin if HbA1c ≥ 9% or symptomatic hyperglycemia",
      "Lifestyle modification — diet and physical activity",
    ],
    copd: [
      "LAMA or LABA bronchodilator (tiotropium, salmeterol)",
      "Inhaled corticosteroid (ICS) for frequent exacerbations",
      "Smoking cessation and pulmonary rehabilitation",
      "Vaccination (Influenza, Pneumococcal)",
    ],
    heartfailure: [
      "ACE inhibitor or ARB (enalapril, losartan)",
      "Beta-blocker (bisoprolol, carvedilol)",
      "MRA (spironolactone, eplerenone)",
      "SGLT2 inhibitor — proven mortality benefit in HFrEF",
      "Loop diuretic (furosemide) for volume overload",
    ],
  };

  const baseTherapy = therapyPlans[disease] || [];

  if (riskCategory === "High") {
    baseTherapy.push("⚠️ High risk: Review adherence, optimize therapy, and consider specialist referral.");
  } else if (riskCategory === "Moderate") {
    baseTherapy.push("📋 Moderate risk: Regular follow-up, reinforce lifestyle and medication adherence.");
  } else {
    baseTherapy.push("✅ Low risk: Continue current management, monitor parameters.");
  }

  return baseTherapy;
}
