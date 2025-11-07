import React from 'react';
import Dashboard from '../Components/Dashboard';

export default function App() {
  return (
    <>
    <div
      style={{
        fontFamily: 'system-ui, Arial, sans-serif',
        padding: 20,
        maxWidth: 600,
        margin: '0 auto',
      }}
    >
      <h1 style={{ color: '#333' }}>ML-Guided Therapy — Demo</h1>
      <p style={{ color: '#555' }}>
        A lightweight demo app for predicting therapy outcomes in Diabetes, COPD, and Heart Failure.
      </p>
      <hr style={{ margin: '16px 0' }} />
      <Dashboard />
    </div>
    </>
  );
}
