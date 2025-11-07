export function predictDiseaseRisk(disease, features) {
  let score = 0;
  let suggestions = [];

  switch (disease) {
    case "diabetes":
      score = 0.4 + (features.hba1c - 7) * 0.05 + (features.bmi - 25) * 0.02;
      if (score > 0.7)
        suggestions.push("High HbA1c — consider intensifying glycemic therapy or adherence review.");
      else if (score > 0.5)
        suggestions.push("Moderate risk — improve diet, check adherence, and monitor HbA1c.");
      else
        suggestions.push("Low risk — continue standard management.");
      break;

    case "copd":
      score = 0.3 + (80 - features.fev1) * 0.01 + features.exacerbations * 0.05;
      if (score > 0.7)
        suggestions.push("Severe COPD — review inhaler therapy, pulmonary rehab, and adherence.");
      else if (score > 0.5)
        suggestions.push("Moderate COPD — optimize inhaler technique, monitor exacerbations.");
      else
        suggestions.push("Stable COPD — maintain current therapy.");
      break;

    case "heartfailure":
      score = 0.4 + (50 - features.lvef) * 0.01 + (features.ntprobnp / 1000) * 0.05;
      if (score > 0.7)
        suggestions.push("High cardiac stress — optimize GDMT, check volume status, cardiology review.");
      else if (score > 0.5)
        suggestions.push("Moderate risk — monitor NT-proBNP and EF, ensure therapy adherence.");
      else
        suggestions.push("Stable HF — continue current medications and follow-up.");
      break;

    default:
      return { error: "Unknown disease type" };
  }

  score = Math.max(0, Math.min(score, 1));

  return {
    risk: score.toFixed(2),
    category: score > 0.7 ? "High" : score > 0.5 ? "Moderate" : "Low",
    suggestions,
  };
}
