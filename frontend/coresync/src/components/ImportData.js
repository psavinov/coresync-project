import React, { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Table from 'react-bootstrap/Table';
import { useAuth } from '../context/AuthContext';
import { useEntitlement } from '../context/useEntitlement';
import { toUserMessage } from '../util/api/errorMessages';
import { IMPORT_TEMPLATES, importTemplateUrl, previewImportAPICall, runImportAPICall } from '../util/api/import.api';
import Chip from './common/Chip';
import UpgradePrompt from './common/UpgradePrompt';

const MAX_BYTES = 1_000_000;
const SEPARATOR = ' · ';
const PATH = ' › ';
const NONE = '—';
const STATUS_TONE = { new: 'success', existing: 'neutral', invalid: 'danger' };

function readText(file) {
  if (typeof file.text === 'function') return file.text();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(file);
  });
}

/**
 * Settings › Security › Import goals and habits (I-15.14): pick a CSV/JSON file, see what it would add row by row
 * (preview), then confirm. Invalid rows are listed with the reason and skipped; nothing is saved before Confirm.
 */
export default function ImportData() {
  const { t } = useTranslation('settings');
  const { profile } = useAuth();
  const fileRef = useRef(null);
  const [content, setContent] = useState(null);
  const [fileName, setFileName] = useState('');
  const [result, setResult] = useState(null);          // the preview
  const [state, setState] = useState({ status: 'idle', message: '' });

  const reset = () => {
    setContent(null); setResult(null); setFileName('');
    if (fileRef.current) fileRef.current.value = '';
  };

  const onFile = async (event) => {
    const file = event.target.files?.[0];
    setResult(null);
    if (!file) return;
    if (file.size > MAX_BYTES) { setState({ status: 'error', message: t('import.too_large') }); return; }
    const text = await readText(file);
    setContent(text); setFileName(file.name);
    setState({ status: 'working', message: '' });
    previewImportAPICall(profile._id, { content: text }, profile.token,
      (data) => { setResult(data); setState({ status: 'idle', message: '' }); },
      (error) => setState({ status: 'error', message: toUserMessage(error, t('import.failed')) }));
  };

  const confirm = () => {
    setState({ status: 'working', message: '' });
    runImportAPICall(profile._id, { content }, profile.token, (data) => {
      const created = data.created || {};
      setState({ status: 'done', message: t('import.done', {
        values: created.values?.length || 0, goals: created.goals?.length || 0, actions: created.actions?.length || 0,
      }) });
      reset();
    }, (error) => setState({ status: 'error', message: toUserMessage(error, t('import.failed')) }));
  };

  const maxValues = useEntitlement('values.max');
  const summary = result?.summary;
  const adds = summary ? summary.values + summary.goals + summary.actions : 0;
  const errorText = (e) => t(`import.error.${String(e.code).toLowerCase()}`, { field: t(`import.field.${e.field}`, e.field) });

  return (
    <section aria-labelledby="import-data-title" className="cs-setting-row mt-4 flex-column align-items-stretch">
      <div>
        <h3 id="import-data-title" className="h6 mb-1">{t('import.title')}</h3>
        <p className="mb-1 small text-muted">{t('import.info')}</p>
        <p className="mb-2 small">
          {t('import.templates')}{' '}
          {IMPORT_TEMPLATES.map((name, i) => (
            <React.Fragment key={name}>{i > 0 && SEPARATOR}<a href={importTemplateUrl(name)} download>{name}</a></React.Fragment>
          ))}
        </p>
        <Form.Group controlId="import-file">
          <Form.Label className="small">{t('import.choose')}</Form.Label>
          <Form.Control ref={fileRef} type="file" size="sm" accept=".csv,.json,.txt,text/csv,application/json"
            onChange={onFile} disabled={state.status === 'working'} />
        </Form.Group>
        <p className={`mb-0 mt-2 small ${state.status === 'error' ? 'text-danger' : 'text-muted'}`} role="status">
          {state.status === 'working' ? t('import.working') : state.message}
        </p>
      </div>

      {result && (
        <div className="mt-3" aria-live="polite">
          <p className="mb-2"><strong>{fileName}</strong>: {t('import.summary', summary)}</p>
          {summary.invalid > 0 && <p className="small text-danger mb-2">{t('import.invalid', { count: summary.invalid })}</p>}
          {result.rows.some((row) => row.errors.some((e) => e.code === 'VALUES_LIMIT')) && (
            <UpgradePrompt feature="values.max" limit={maxValues} className="mb-2" />
          )}
          <div style={{ maxHeight: '20rem', overflowY: 'auto' }}>
            <Table size="sm" className="small mb-2">
              <caption className="visually-hidden">{t('import.table_caption')}</caption>
              <thead><tr>
                <th scope="col">{t('import.col.row')}</th><th scope="col">{t('import.col.item')}</th>
                <th scope="col">{t('import.col.status')}</th>
              </tr></thead>
              <tbody>
                {result.rows.map((row) => (
                  <tr key={row.row}>
                    <td>{row.row}</td>
                    <td>{[row.value, row.goal, row.action].filter(Boolean).join(PATH) || NONE}
                      {row.errors.length > 0 && (
                        <ul className="mb-0 ps-3 text-danger">{row.errors.map((e) => <li key={`${e.field}-${e.code}`}>{errorText(e)}</li>)}</ul>
                      )}
                    </td>
                    <td><Chip variant="status" tone={STATUS_TONE[row.status]}>{t(`import.status.${row.status}`)}</Chip></td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
          <div className="d-flex gap-2">
            <Button size="sm" variant="primary" onClick={confirm} disabled={!adds || state.status === 'working'}>
              {t('import.confirm', { count: adds })}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => { reset(); setState({ status: 'idle', message: '' }); }}>
              {t('import.cancel')}
            </Button>
          </div>
        </div>
      )}
    </section>
  );
}
