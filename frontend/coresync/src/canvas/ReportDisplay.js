import { useEffect, useState } from "react";
import { formatNumber } from '../util/numbers';
import { useTranslation } from 'react-i18next';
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
  const { t } = useTranslation('report');
  const { t: tc } = useTranslation();
  const { t: tCanvas } = useTranslation('canvas');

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
        setErrorMessage(error.message || t('load_failed'));
      }
    );
  }, [setReport, profile._id, profile.token, t]);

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
      setErrorMessage(t('pdf.failed'));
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
              <span className="visually-hidden">{tc('app.loading')}</span>
            </Spinner>
          </div>
        )}
        <Modal.Header className="d-flex justify-content-between" closeButton={!loading} onHide={() => setOpen(false)}>
          <Modal.Title as="h2" id="report-title" className="h4 text-start flex-grow-1">{t('title', { name: profile.name })}</Modal.Title>
          <Button size="sm" variant="light" onClick={() => saveAsPDF()} disabled={exporting} aria-label={t('pdf.download_label')} title={t('pdf.download')}>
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
              <h3 className="h5">{t('overview.title')}</h3>
              <Table striped bordered hover responsive>
                <thead>
                  <tr>
                    <th style={{ width: '30%' }}>{t('overview.value')}</th>
                    <th className="text-center" style={{ width: '10%' }}>{t('overview.score')}</th>
                    <th style={{ width: 'auto' }}>{t('overview.explanation')}</th>
                  </tr>
                </thead>
                <tbody>
                  {report && report.values.map((value, index) => {
                    // FE-06: a coefficient of 0 is a perfect score, not "no goals".
                    const coefficient = report.values_coefficients[value._id];
                    const hasGoals = typeof coefficient === "number";
                    const valueScore = hasGoals ? formatNumber(coefficient, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : t('overview.not_available');
                    const backgroundColor = scoreClass(coefficient);

                    const valueGoals = report.goals.filter((goal) => goal.value_id === value._id);
                    const goalsAverage = valueGoals.reduce((acc, goal) => acc + goal.weight, 0) / (valueGoals.length || 1);

                    let explanation = t('overview.explain.aligned');

                    if (!hasGoals) {
                      explanation = t('overview.explain.none');
                    } else if (goalsAverage > value.weight) {
                      explanation = t('overview.explain.over');
                    } else if (goalsAverage < value.weight) {
                      explanation = t('overview.explain.under');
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
                <h3 className="h5">{t('insight.values_without_goals.title')}</h3>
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

                <p className={styles.reportSectionDescription}>{t('insight.values_without_goals.body')}</p>
              </div>
            )}

            {report && report.values_with_too_many_goals.length > 0 && (
              <div className={styles.reportSection}>
                <h3 className="h5">{t('insight.too_many_ongoing.title')}</h3>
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

                <p className={styles.reportSectionDescription}>{t('insight.too_many_ongoing.body')}</p>
              </div>
            )}

            {report && report.many_low_priority_values && (
              <div className={styles.reportSection}>
                <h3 className="h5">{t('insight.many_low_priority_values.title')}</h3>
                <p className={styles.reportSectionDescription}>{t('insight.many_low_priority_values.body')}</p>
              </div>
            )}

            {report && report.expired_goals.length > 0 && (
              <div className={styles.reportSection}>
                <h3 className="h5">{t('insight.overdue_goals.title')}</h3>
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

                <p className={styles.reportSectionDescription}>{t('insight.overdue_goals.body')}</p>
              </div>
            )}

            {report && (report.goals_without_min.length > 0 || report.goals_without_mid.length > 0 || report.goals_without_max.length > 0) && (() => {
              const missingCriteria = new Set();
              report.goals_without_min.forEach((goalId) => missingCriteria.add(goalId));
              report.goals_without_mid.forEach((goalId) => missingCriteria.add(goalId));
              report.goals_without_max.forEach((goalId) => missingCriteria.add(goalId));

              return (
                <div className={styles.reportSection}>
                  <h3 className="h5">{t('insight.goals_without_targets.title')}</h3>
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
                          {missingMin && (<div className={`${styles.targetLabel} d-inline ms-1 translate-middle font-monospace p-1 border-danger rounded-pill`}>{tCanvas('target.min_short')}</div>)}
                          {missingMid && (<div className={`${styles.targetLabel} d-inline ms-1 translate-middle font-monospace p-1 border-danger rounded-pill`}>{tCanvas('target.mid_short')}</div>)}
                          {missingMax && (<div className={`${styles.targetLabel} d-inline ms-1 translate-middle font-monospace p-1 border-danger rounded-pill`}>{tCanvas('target.max_short')}</div>)}
                        </li>
                      );
                    })}
                  </ul>

                  <p className={styles.reportSectionDescription}>{t('insight.goals_without_targets.body')}</p>
                </div>
              );
            })()}

            {report && report.many_high_priority_goals && (
              <div className={styles.reportSection}>
                <h3 className="h5">{t('insight.many_high_priority_goals.title')}</h3>
                <p className={styles.reportSectionDescription}>{t('insight.many_high_priority_goals.body')}</p>
              </div>
            )}

            {report && report.many_low_priority_goals && (
              <div className={styles.reportSection}>
                <h3 className="h5">{t('insight.many_low_priority_goals.title')}</h3>
                <p className={styles.reportSectionDescription}>{t('insight.many_low_priority_goals.body')}</p>
              </div>
            )}
          </div>
        </Modal.Body>
        <Modal.Footer>
            <Button variant="info" onClick={() => saveAsPDF()} disabled={exporting}>
              <Icon name="file-pdf" className="fw-bold me-1" />{t('pdf.save')}
            </Button>
            <Button variant="secondary" onClick={() => setOpen(false)} disabled={loading}>{tc('action.close')}</Button>
        </Modal.Footer>
      </Modal.Dialog>
    </DialogShell>
  );
}

export default ReportDisplay;