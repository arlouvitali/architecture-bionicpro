import React, { useState } from 'react';
import { useKeycloak } from '@react-keycloak/web';

type ReportTotals = {
  telemetry_event_count: number;
  session_count: number;
  movement_count: number;
  anomaly_count: number;
  active_minutes: number;
  average_signal_strength: number;
  average_battery_level: number;
};

type ProsthesisReport = {
  prosthesis_id: string;
  prosthesis_model: string;
  totals: ReportTotals;
};

type DailyReport = ReportTotals & {
  report_date: string;
};

type ReportResponse = {
  user_id: string;
  full_name: string;
  email: string;
  country: string;
  available_through: string;
  period: {
    start_date: string;
    end_date: string;
  };
  totals: ReportTotals;
  prostheses: ProsthesisReport[];
  daily: DailyReport[];
};

const getDefaultDateValue = (daysOffset: number): string => {
  const value = new Date();
  value.setDate(value.getDate() + daysOffset);
  return value.toISOString().slice(0, 10);
};

const formatDate = (value: string): string =>
  new Intl.DateTimeFormat('ru-RU').format(new Date(value));

const ReportPage: React.FC = () => {
  const { keycloak, initialized } = useKeycloak();
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [startDate, setStartDate] = useState(getDefaultDateValue(-7));
  const [endDate, setEndDate] = useState(getDefaultDateValue(-1));

  const loadReport = async () => {
    if (!keycloak?.authenticated) {
      setError('Not authenticated');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      await keycloak.updateToken(30);

      const params = new URLSearchParams({
        start_date: startDate,
        end_date: endDate
      });

      const response = await fetch(`${process.env.REACT_APP_API_URL}/reports?${params.toString()}`, {
        headers: {
          'Authorization': `Bearer ${keycloak.token}`
        }
      });

      const payload = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(payload?.detail || 'Unable to build report');
      }

      setReport(payload as ReportResponse);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const downloadJson = () => {
    if (!report) {
      return;
    }

    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: 'application/json'
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `bionicpro-report-${report.user_id}-${report.period.start_date}-${report.period.end_date}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  };

  if (!initialized) {
    return <div>Loading...</div>;
  }

  if (!keycloak.authenticated) {
    return (
      <div className="app-shell">
        <div className="card auth-card">
          <p className="eyebrow">BionicPRO Reports</p>
          <h1 className="page-title">Secure prosthetic analytics</h1>
          <p className="page-subtitle">
            Sign in with Keycloak to request your own prepared report from ClickHouse.
          </p>
          <button
            onClick={() => keycloak.login()}
            className="primary-button"
          >
            Login with PKCE
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <div className="card report-card">
        <div className="report-header">
          <div>
            <p className="eyebrow">Prepared report</p>
            <h1 className="page-title">Usage reports</h1>
            <p className="page-subtitle">
              Signed in as <strong>{keycloak.tokenParsed?.preferred_username}</strong>.
            </p>
          </div>

          <button
            onClick={() => keycloak.logout({ redirectUri: window.location.origin })}
            className="secondary-button"
          >
            Logout
          </button>
        </div>

        <div className="date-grid">
          <label className="field">
            <span>Start date</span>
            <input
              type="date"
              value={startDate}
              onChange={(event) => setStartDate(event.target.value)}
            />
          </label>

          <label className="field">
            <span>End date</span>
            <input
              type="date"
              value={endDate}
              onChange={(event) => setEndDate(event.target.value)}
            />
          </label>
        </div>

        <button
          onClick={loadReport}
          disabled={loading}
          className="primary-button"
        >
          {loading ? 'Generating report...' : 'Generate report'}
        </button>

        {error && (
          <div className="error-banner">
            {error}
          </div>
        )}

        {report && (
          <div className="report-result">
            <div className="report-header">
              <div>
                <h2 className="section-title">{report.full_name}</h2>
                <p className="section-subtitle">
                  Available through {formatDate(report.available_through)}.
                </p>
              </div>

              <button onClick={downloadJson} className="secondary-button">
                Download JSON
              </button>
            </div>

            <div className="summary-grid">
              <div className="metric-card">
                <span>Telemetry events</span>
                <strong>{report.totals.telemetry_event_count}</strong>
              </div>
              <div className="metric-card">
                <span>Sessions</span>
                <strong>{report.totals.session_count}</strong>
              </div>
              <div className="metric-card">
                <span>Movements</span>
                <strong>{report.totals.movement_count}</strong>
              </div>
              <div className="metric-card">
                <span>Anomalies</span>
                <strong>{report.totals.anomaly_count}</strong>
              </div>
              <div className="metric-card">
                <span>Avg signal</span>
                <strong>{report.totals.average_signal_strength}</strong>
              </div>
              <div className="metric-card">
                <span>Avg battery</span>
                <strong>{report.totals.average_battery_level}</strong>
              </div>
            </div>

            <div className="table-block">
              <h3 className="section-title">By prosthesis</h3>
              <table>
                <thead>
                  <tr>
                    <th>Prosthesis</th>
                    <th>Model</th>
                    <th>Sessions</th>
                    <th>Movements</th>
                    <th>Anomalies</th>
                  </tr>
                </thead>
                <tbody>
                  {report.prostheses.map((item) => (
                    <tr key={item.prosthesis_id}>
                      <td>{item.prosthesis_id}</td>
                      <td>{item.prosthesis_model}</td>
                      <td>{item.totals.session_count}</td>
                      <td>{item.totals.movement_count}</td>
                      <td>{item.totals.anomaly_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="table-block">
              <h3 className="section-title">Daily breakdown</h3>
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Events</th>
                    <th>Sessions</th>
                    <th>Movements</th>
                    <th>Avg signal</th>
                    <th>Avg battery</th>
                  </tr>
                </thead>
                <tbody>
                  {report.daily.map((day) => (
                    <tr key={day.report_date}>
                      <td>{formatDate(day.report_date)}</td>
                      <td>{day.telemetry_event_count}</td>
                      <td>{day.session_count}</td>
                      <td>{day.movement_count}</td>
                      <td>{day.average_signal_strength}</td>
                      <td>{day.average_battery_level}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ReportPage;
