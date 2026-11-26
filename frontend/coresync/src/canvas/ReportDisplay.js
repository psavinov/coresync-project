import { useEffect, useState } from "react";
import Modal from 'react-bootstrap/Modal';
import Button from 'react-bootstrap/Button';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from "../context/AuthContext";
import { generateReportAPICall } from "../util/api/report.api";
import Table from 'react-bootstrap/Table';
import DialogShell from "../components/common/DialogShell";
import Icon from '../components/common/Icon';
import styles from './canvas.module.css';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';

export function scoreClass(coefficient) {
  if (typeof coefficient !== "number") return "bg-info";
  if (coefficient === 0) return "bg-success text-white";
  if (coefficient < 3) return "bg-warning text-black";
  return "bg-danger text-white";
}

const byId = (items) => Object.fromEntries((items || []).map((item) => [item._id, item]));

function ReportDisplay({setOpen}) {
  const { resolved: screenTheme } = useTheme();
  const { profile } = useAuth();

  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");
  const [report, setReport] = useState(null);

  useEffect(() => {
    generateReportAPICall(
      profile._id,
      profile.token,
      (response) => {
        setLoading(false);
        setReport(response);
      },
      (error) => {
        setLoading(false);
        setErrorMessage(error.message || "An error occurred while fetching the report, please try again later.");
      }
    );
  }, [setReport, profile._id, profile.token]);

  const valuesById = byId(report?.values);
  const goalsById = byId(report?.goals);

  const [exporting, setExporting] = useState(false);
  const theme = exporting ? 'light' : screenTheme;      // value accents for the light PDF

  // html2pdf (jsPDF + html2canvas, ~800 kB) is only downloaded when a PDF is requested (FE-19).
  const saveAsPDF = async () => {
    const element = document.getElementById('coresync-report');
    setExporting(true);
    // PDFs are always light (plans/09 §9.7.4): the tokens are re-declared on [data-bs-theme="light"] subtrees.
    element.setAttribute('data-bs-theme', 'light');
    try {
      const { default: html2pdf } = await import('html2pdf.js');
      await html2pdf().from(element).save(
        `${profile.name.replace(/[^\w]/g, '_')}_coresync_report.pdf`,
      );
    } catch (error) {
      setErrorMessage("Unable to create the PDF, please try again.");
    } finally {
      element.removeAttribute('data-bs-theme');
      setExporting(false);
    }
  };

  return (
    <DialogShell className="report-modal" onClose={loading ? undefined : () => setOpen(false)} labelledBy="report-title">
      <Modal.Dialog centered={true} fullscreen={true} size="xl" className="report-modal-content">
        {loading && (
          <div className="spinner-overlay d-flex">
            <Spinner animation="border" role="status" className="loading-spinner">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        )}
        <Modal.Header className="d-flex justify-content-between" closeButton={!loading} onHide={() => setOpen(false)}>
          <Modal.Title as="h2" id="report-title" className="h4 text-start flex-grow-1">CoreSync Report for {profile.name}</Modal.Title>
          <Button size="sm" variant="light" onClick={() => saveAsPDF()} disabled={exporting} aria-label="Download the report as PDF" title="Download PDF">
            <Icon name="file-pdf" className="fw-bold" />
          </Button>
        </Modal.Header>
        <Modal.Body>
          {errorMessage && (
            <Alert className="mt-1 mb-2" variant="danger" onClose={() => setErrorMessage('')} dismissible>
                <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
            </Alert>
          )}

          <div id="coresync-report" className={`${styles.report} p-2`}>

            <div className={styles.reportSection}>
              <h3 className="h5">Values insights</h3>
              <Table striped bordered hover responsive>
                <thead>
                  <tr>
                    <th style={{ width: '30%' }}>Value</th>
                    <th className="text-center" style={{ width: '10%' }}>Score</th>
                    <th style={{ width: 'auto' }}>Explanation</th>
                  </tr>
                </thead>
                <tbody>
                  {report && report.values.map((value, index) => {
                    // FE-06: a coefficient of 0 is a perfect score, not "no goals".
                    const coefficient = report.values_coefficients[value._id];
                    const hasGoals = typeof coefficient === "number";
                    const valueScore = hasGoals ? coefficient.toFixed(2) : "N/A";
                    const backgroundColor = scoreClass(coefficient);

                    const valueGoals = report.goals.filter((goal) => goal.value_id === value._id);
                    const goalsAverage = valueGoals.reduce((acc, goal) => acc + goal.weight, 0) / (valueGoals.length || 1);

                    let explanation = "Your goals are well balanced with the importance of this value.";

                    if (!hasGoals) {
                      explanation = "There are no goals for this value, it is either not important at all or you need to set some goals for it.";
                    } else if (goalsAverage > value.weight) {
                      explanation = "It seems that there is too much effort to reach the goal which is not super-important for you. Maybe you can start taking more actions contributing to something more important than this value.";
                    } else if (goalsAverage < value.weight) {
                      explanation = "It makes sense to prioritize more goals / action items you have related to this value. There is not enough keeping in mind the importance of the value.";
                    }

                    return (
                      <tr key={index}>
                        <td>
                          <Icon name="heart" filled className={`me-1 ${styles.valueAccent}`} style={valueColorVars(value.color, theme)} />{value.title}
                        </td>
                        <td className={`${backgroundColor} fw-bold text-center align-middle`}>{valueScore}</td>
                        <td>{explanation}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </Table>
            </div>

            {report && report.values_without_goals.length > 0 && (
              <div className={styles.reportSection}>
                <h3 className="h5">You have some values without corresponding goals</h3>
                <ul>
                  {report.values_without_goals.map((valueId, index) => {
                    const value = valuesById[valueId];
                    if (!value) return null;

                    return (
                      <li key={index}>
                        <Icon name="heart" filled className={`me-1 ${styles.valueAccent}`} style={valueColorVars(value.color, theme)} /> {value.title}
                      </li>
                    );
                  })}
                </ul>

                <p className={styles.reportSectionDescription}>
                  Proper planning could help you to contribute more to the things which are important for you (your core values).
                  Or the reason could be that those values are not really important and it's time to find something else?
                </p>
              </div>
            )}

            {report && report.values_with_too_many_goals.length > 0 && (
              <div className={styles.reportSection}>
                <h3 className="h5">You have some values with too many lifetime goals</h3>
                <ul>
                  {report.values_with_too_many_goals.map((valueId, index) => {
                    const value = valuesById[valueId];
                    if (!value) return null;

                    return (
                      <li key={index}>
                        <Icon name="heart" filled className={`me-1 ${styles.valueAccent}`} style={valueColorVars(value.color, theme)} /> {value.title}
                      </li>
                    );
                  })}
                </ul>

                <p className={styles.reportSectionDescription}>
                  Having many lifetime goals simultaneously can lead to dilution of focus and energy, making it challenging to make significant progress in any single direction. Prioritizing and concentrating efforts on a few key goals allows for better allocation of resources and increases the likelihood of achieving meaningful outcomes.
                </p>
              </div>
            )}

            {report && report.many_low_priority_values && (
              <div className={styles.reportSection}>
                <h3 className="h5">More than 70% of your values are low-priority values</h3>
                <p className={styles.reportSectionDescription}>
                  Having numerous low-priority life values can lead to a lack of focus and clarity, causing individuals to invest time and energy in pursuits that do not align with their long-term aspirations or contribute meaningfully to their overall well-being.
                </p>
              </div>
            )}

            {report && report.expired_goals.length > 0 && (
              <div className={styles.reportSection}>
                <h3 className="h5">You have some goals with missed deadline</h3>
                <ul>
                  {report.expired_goals.map((goalId, index) => {
                    const goal = goalsById[goalId];
                    if (!goal) return null;
                    const value = valuesById[goal.value_id];

                    return (
                      <li key={index}>
                        <Icon name="flag" filled className={`me-1 ${styles.valueAccent}`} style={valueColorVars(value?.color, theme)} /> {goal.title}
                      </li>
                    );
                  })}
                </ul>

                <p className={styles.reportSectionDescription}>
                  Meeting goal deadlines is crucial as it fosters accountability, maintains momentum, and provides a sense of accomplishment. However, flexibility in adjusting deadlines enables individuals to adapt to changing circumstances, refine strategies, and set realistic targets conducive to sustained progress and personal growth. Please review deadlines and adjust as necessary to ensure continued progress towards your goals.
                </p>
              </div>
            )}

            {report && (report.goals_without_min.length > 0 || report.goals_without_mid.length > 0 || report.goals_without_max.length > 0) && (() => {
              const missingCriteria = new Set();
              report.goals_without_min.forEach((goalId) => missingCriteria.add(goalId));
              report.goals_without_mid.forEach((goalId) => missingCriteria.add(goalId));
              report.goals_without_max.forEach((goalId) => missingCriteria.add(goalId));

              return (
                <div className={styles.reportSection}>
                  <h3 className="h5">You have some goals with missing acceptance criteria</h3>
                  <ul>
                    {(Array.from(missingCriteria)).map((goalId, index) => {
                      const goal = goalsById[goalId];
                      if (!goal) return null;
                      const value = valuesById[goal.value_id];

                      const missingMin = report.goals_without_min.includes(goalId);
                      const missingMid = report.goals_without_mid.includes(goalId);
                      const missingMax = report.goals_without_max.includes(goalId);

                      return (
                        <li key={index}>
                          <Icon name="flag" filled className={`me-1 ${styles.valueAccent}`} style={valueColorVars(value?.color, theme)} /> {goal.title}
                          {missingMin && (<div className={`${styles.targetLabel} d-inline ms-1 translate-middle font-monospace p-1 border-danger rounded-pill`}>min.</div>)}
                          {missingMid && (<div className={`${styles.targetLabel} d-inline ms-1 translate-middle font-monospace p-1 border-danger rounded-pill`}>100%</div>)}
                          {missingMax && (<div className={`${styles.targetLabel} d-inline ms-1 translate-middle font-monospace p-1 border-danger rounded-pill`}>max.</div>)}
                        </li>
                      );
                    })}
                  </ul>

                  <p className={styles.reportSectionDescription}>
                    Establishing clear measurement criteria for goals is essential as it provides a tangible benchmark for progress evaluation and enables individuals to track their advancement effectively. Moreover, well-defined measurement criteria facilitate informed decision-making, allowing for adjustments in strategies and resource allocation to optimize goal attainment.
                  </p>
                </div>
              );
            })()}

            {report && report.many_high_priority_goals && (
              <div className={styles.reportSection}>
                <h3 className="h5">More than a half of your goals are high-priority goals</h3>
                <p className={styles.reportSectionDescription}>
                  Having many high priority goals can lead to overwhelm and difficulty in allocating adequate time and resources to each goal, potentially resulting in decreased effectiveness and a higher likelihood of burnout.
                </p>
              </div>
            )}

            {report && report.many_low_priority_goals && (
              <div className={styles.reportSection}>
                <h3 className="h5">More than 70% of your goals are low-priority goals</h3>
                <p className={styles.reportSectionDescription}>
                  Maintaining numerous low-priority goals can scatter focus and resources, hindering meaningful progress on more significant objectives and potentially leading to a sense of dissatisfaction or unfulfillment due to spreading efforts too thin.
                </p>
              </div>
            )}
          </div>
        </Modal.Body>
        <Modal.Footer>
            <Button variant="info" onClick={() => saveAsPDF()} disabled={exporting}>
              <Icon name="file-pdf" className="fw-bold me-1" />Save as PDF
            </Button>
            <Button variant="secondary" onClick={() => setOpen(false)} disabled={loading}>Close</Button>
        </Modal.Footer>
      </Modal.Dialog>
    </DialogShell>
  );
}

export default ReportDisplay;