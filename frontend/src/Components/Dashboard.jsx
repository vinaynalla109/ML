import React, { useState, useEffect } from "react";
import axios from "axios";
import "../Styles/Dashboard.css";

const diseaseTemplates = {
  diabetes: { age: 60, bmi: 30, hba1c: 8, duration: 5 },
  copd: { age: 70, fev1: 50, exacerbations: 1, packyears: 30 },
  heartfailure: { age: 72, lvef: 35, ntprobnp: 900, creatinine: 1.2 },
};

export default function Dashboard() {
  const [disease, setDisease] = useState("diabetes");
  const [features, setFeatures] = useState(diseaseTemplates[disease]);
  const [result, setResult] = useState(null);

  useEffect(() => {
    setFeatures(diseaseTemplates[disease]);
    setResult(null);
  }, [disease]);

  const handleChange = (key, value) => {
    setFeatures((prev) => ({ ...prev, [key]: Number(value) }));
  };

  const callPredict = async () => {
    try {
      const res = await axios.post("http://localhost:8000/predict", {
        disease,
        features,
      });
      setResult(res.data);
    } catch (e) {
      setResult({ error: e.message });
    }
  };

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <div className="clinic-badge">MD</div>
        <div className="title-block">
          <h2>🧠 ML-Guided Therapy Dashboard</h2>
          <p>Personalized medication & therapy suggestions</p>
        </div>
      </div>

      <div className="dashboard-grid">
        <div className="card controls">
          <div className="field">
            <label> Disease Model:</label>
            <select value={disease} onChange={(e) => setDisease(e.target.value)}>
              <option value="diabetes">Diabetes</option>
              <option value="copd">COPD</option>
              <option value="heartfailure">Heart Failure</option>
            </select>
          </div>

          <div style={{ marginTop: 6 }}>
            {Object.entries(features).map(([key, val]) => (
              <div key={key} className="field">
                <label>{key.toUpperCase()}:</label>
                <input
                  type="number"
                  value={val}
                  onChange={(e) => handleChange(key, e.target.value)}
                />
              </div>
            ))}
          </div>

          <div className="btn-row">
            <button className="btn-primary" onClick={callPredict}>Predict</button>
            <button
              className="btn-ghost"
              onClick={() => {
                setFeatures(diseaseTemplates[disease]);
                setResult(null);
              }}
            >
              Reset
            </button>
          </div>
        </div>

        <div className="right-column">
          <div className="card patient-card">
            <div className="patient-info">
              <strong>Patient: Demo Patient</strong>
              <span>Model: {disease}</span>
            </div>
            <div style={{ textAlign: "right", color: "var(--muted)" }}>Session</div>
          </div>

          <div className="card prescription">
            <h3>Therapy & Medication</h3>
            {result && result.medications ? (
              <div className="med-list">
                {result.medications.map((m, i) => (
                  <div key={i} className="med-pill">{m}</div>
                ))}
              </div>
            ) : (
              <div className="med-list">
                <div className="med-pill">Medication A</div>
                <div className="med-pill">Medication B</div>
                <div className="med-pill">Therapy: 3x / week</div>
              </div>
            )}
          </div>

          <div className="card">
            <h3>Model Output</h3>
            <div className="result-pre">
              <pre style={{margin:0}}>{result ? JSON.stringify(result, null, 2) : "Awaiting input..."}</pre>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
