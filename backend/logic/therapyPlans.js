export function getTherapyPlan(disease, features) {
  switch (disease) {
    case "diabetes":
      return {
        medications: ["Metformin", "SGLT2 Inhibitor"],
        therapy: "Diet + Exercise (3x/week)"
      };

    case "copd":
      return {
        medications: ["LABA Inhaler", "ICS Inhaler"],
        therapy: "Pulmonary Rehab (2x/week)"
      };

    case "heartfailure":
      return {
        medications: ["ACE Inhibitor", "Beta-Blocker", "MRA"],
        therapy: "Salt restriction + Cardiac Rehab"
      };

    default:
      return {
        medications: [],
        therapy: "Not Available"
      };
  }
}
