import express from "express";
import cors from "cors";
import bodyParser from "body-parser";
import { getTherapyPlan } from "./logic/therapyPlans.js";
import { checkDrugInteractions } from "./logic/drugInteractions.js";

const app = express();
app.use(cors());
app.use(bodyParser.json());

// ✅ Prediction API
app.post("/predict", (req, res) => {
  try {
    const { disease, features } = req.body;

    const therapyData = getTherapyPlan(disease, features);

    // Run drug interaction check
    const interactions = checkDrugInteractions(disease, therapyData.medications);

    return res.json({
      disease,
      features,
      medications: therapyData.medications,
      therapy: therapyData.therapy,
      interactionWarnings: interactions,
    });

  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.listen(8000, () => console.log("✅ Backend running on http://localhost:8000"));
