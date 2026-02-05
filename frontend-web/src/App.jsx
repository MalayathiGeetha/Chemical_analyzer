import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  PointElement,
  LineElement,
  ScatterController,
} from 'chart.js';
import { Bar, Scatter } from 'react-chartjs-2';
import './App.css';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  PointElement,
  LineElement,
  ScatterController
);

const API_BASE = 'http://localhost:8000/api';

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [credentials, setCredentials] = useState({ username: 'admin', password: 'admin123' });
  const [history, setHistory] = useState([]);
  const [currentData, setCurrentData] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (isLoggedIn) {
      fetchHistory();
    }
  }, [isLoggedIn]);

  const fetchHistory = async () => {
    try {
      const resp = await axios.get(`${API_BASE}/history/`, {
        auth: { username: credentials.username, password: credentials.password }
      });
      setHistory(resp.data);
      if (resp.data.length > 0) {
        setCurrentData(resp.data[0]);
      }
    } catch (err) {
      console.error("Fetch history failed", err);
    }
  };

  const handleLogin = (e) => {
    e.preventDefault();
    // In a real app, we'd verify with an API call
    setIsLoggedIn(true);
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setLoading(true);
    try {
      const resp = await axios.post(`${API_BASE}/upload/`, formData, {
        auth: { username: credentials.username, password: credentials.password },
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setCurrentData(resp.data);
      fetchHistory();
    } catch (err) {
      alert("Upload failed: " + (err.response?.data?.error || err.message));
    } finally {
      setLoading(false);
    }
  };

  const downloadReport = async (id) => {
    try {
      const resp = await axios.get(`${API_BASE}/report/${id}/`, {
        auth: { username: credentials.username, password: credentials.password },
        responseType: 'blob'
      });
      const url = window.URL.createObjectURL(new Blob([resp.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `report_${id}.pdf`);
      document.body.appendChild(link);
      link.click();
    } catch (err) {
      alert("Report download failed");
    }
  };

  const downloadCSV = async (id, filename) => {
    try {
      const resp = await axios.get(`${API_BASE}/export-csv/${id}/`, {
        auth: { username: credentials.username, password: credentials.password },
        responseType: 'blob'
      });
      const url = window.URL.createObjectURL(new Blob([resp.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', filename || `data_${id}.csv`);
      document.body.appendChild(link);
      link.click();
    } catch (err) {
      alert("CSV export failed");
    }
  };

  if (!isLoggedIn) {
    return (
      <div className="login-container">
        <div className="glass-card login-form">
          <h2>Login to Chemical Visualizer</h2>
          <form onSubmit={handleLogin}>
            <input
              type="text"
              placeholder="Username"
              value={credentials.username}
              onChange={(e) => setCredentials({ ...credentials, username: e.target.value })}
            />
            <input
              type="password"
              placeholder="Password"
              value={credentials.password}
              onChange={(e) => setCredentials({ ...credentials, password: e.target.value })}
            />
            <button type="submit" className="btn" style={{ width: '100%' }}>Sign In</button>
          </form>
        </div>
      </div>
    );
  }

  const chartDataGrouped = currentData ? {
    labels: Object.keys(currentData.summary.type_distribution),
    datasets: [{
      label: 'Equipment Count',
      data: Object.values(currentData.summary.type_distribution),
      backgroundColor: 'rgba(99, 102, 241, 0.5)',
      borderColor: 'rgba(99, 102, 241, 1)',
      borderWidth: 1,
    }]
  } : null;

  const barChartOptions = {
    responsive: true,
    plugins: {
      legend: { position: 'top', labels: { color: '#f8fafc' } },
      title: { display: true, text: 'Equipment Type Distribution', color: '#f8fafc' },
    },
    scales: {
      y: { ticks: { color: '#94a3b8' } },
      x: { ticks: { color: '#94a3b8' } }
    }
  };

  const scatterData = currentData ? {
    datasets: [{
      label: 'Pressure vs Temperature',
      data: currentData.summary.correlation_data,
      backgroundColor: 'rgba(192, 132, 252, 0.6)',
      pointRadius: 6,
    }]
  } : null;

  const scatterOptions = {
    responsive: true,
    plugins: {
      legend: { labels: { color: '#f8fafc' } },
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.raw.name}: P=${ctx.raw.x}, T=${ctx.raw.y}`
        }
      }
    },
    scales: {
      x: { title: { display: true, text: 'Pressure (bar)', color: '#94a3b8' }, ticks: { color: '#94a3b8' } },
      y: { title: { display: true, text: 'Temperature (°C)', color: '#94a3b8' }, ticks: { color: '#94a3b8' } }
    }
  };

  return (
    <div className="app-container">
      <header className="header">
        <h1>Chemical Equipment Visualizer</h1>
        <div className="user-info">
          <span>Welcome, {credentials.username}</span>
          <button className="btn btn-secondary" style={{ marginLeft: '1rem' }} onClick={() => setIsLoggedIn(false)}>Logout</button>
        </div>
      </header>

      <div className="upload-section glass-card">
        <h3>Upload New Equipment Data</h3>
        <p className="text-secondary">Select a CSV file to analyze</p>
        <label className="btn" style={{ marginTop: '1rem', display: 'inline-block' }}>
          {loading ? 'Processing...' : 'Choose File'}
          <input type="file" accept=".csv" onChange={handleFileUpload} disabled={loading} />
        </label>
      </div>

      {currentData && (
        <div className="results-section">
          <div className="glass-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2>Analysis for {currentData.filename || 'Uploaded File'}</h2>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button className="btn btn-secondary" onClick={() => downloadCSV(currentData.id, currentData.filename)}>Export CSV</button>
                <button className="btn" onClick={() => downloadReport(currentData.id)}>Download PDF Report</button>
              </div>
            </div>

            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-label">Total Equipment</div>
                <div className="stat-value">{currentData.summary.total_count}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Avg. Flowrate</div>
                <div className="stat-value">{currentData.summary.averages.Flowrate.toFixed(2)}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Avg. Pressure</div>
                <div className="stat-value">{currentData.summary.averages.Pressure.toFixed(2)}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Avg. Temperature</div>
                <div className="stat-value">{currentData.summary.averages.Temperature.toFixed(2)}</div>
              </div>
              <div className="stat-card" style={{ borderColor: currentData.summary.anomalies_count > 0 ? '#ef4444' : 'var(--glass-border)' }}>
                <div className="stat-label">Anomalies Detected</div>
                <div className="stat-value" style={{ color: currentData.summary.anomalies_count > 0 ? '#ef4444' : '#22c55e' }}>
                  {currentData.summary.anomalies_count}
                </div>
              </div>
            </div>

            <div className="charts-container" style={{ marginTop: '2rem' }}>
              <div className="glass-card" style={{ background: 'rgba(0,0,0,0.2)' }}>
                <Bar options={barChartOptions} data={chartDataGrouped} />
              </div>
              <div className="glass-card" style={{ background: 'rgba(0,0,0,0.2)' }}>
                <Scatter options={scatterOptions} data={scatterData} />
              </div>
              <div className="glass-card" style={{ background: 'rgba(0,0,0,0.2)', overflowY: 'auto', maxHeight: '400px', gridColumn: '1 / -1' }}>
                <h3>Detailed Equipment List</h3>
                <table style={{ width: '100%', textAlign: 'left', fontSize: '0.8rem', borderCollapse: 'collapse' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--glass-border)' }}>
                      <th style={{ padding: '0.5rem' }}>Name</th>
                      <th style={{ padding: '0.5rem' }}>Type</th>
                      <th style={{ padding: '0.5rem' }}>Pressure</th>
                      <th style={{ padding: '0.5rem' }}>Temp</th>
                      <th style={{ padding: '0.5rem' }}>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {currentData.data.map((row, i) => {
                      const isAnomaly = row.Pressure_status === 'Critical' || row.Temperature_status === 'Critical';
                      return (
                        <tr key={i} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                          <td style={{ padding: '0.5rem' }}>{row['Equipment Name']}</td>
                          <td style={{ padding: '0.5rem' }}>{row['Type']}</td>
                          <td style={{ padding: '0.5rem' }}>{row['Pressure']}</td>
                          <td style={{ padding: '0.5rem' }}>{row['Temperature']}</td>
                          <td style={{ padding: '0.5rem' }}>
                            <span className={`badge badge-${isAnomaly ? 'critical' : 'normal'}`}>
                              {isAnomaly ? 'Critical' : 'Normal'}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="history-section glass-card">
        <h2>Recent Uploads</h2>
        {history.map(item => (
          <div key={item.id} className="history-item">
            <div>
              <div style={{ fontWeight: 600 }}>{item.filename}</div>
              <div className="text-secondary" style={{ fontSize: '0.8rem' }}>{new Date(item.upload_date).toLocaleString()}</div>
            </div>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button className="btn btn-secondary" onClick={() => setCurrentData(item)}>View</button>
              <button className="btn btn-secondary" onClick={() => downloadCSV(item.id, item.filename)}>CSV</button>
              <button className="btn btn-secondary" onClick={() => downloadReport(item.id)}>PDF</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;
