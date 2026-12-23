import { useTranslation } from 'react-i18next';
import Form from 'react-bootstrap/Form';
import { FieldError } from '../components/common/FormErrors';
import { LEVELS } from './ActionItem';

const UNIT = 'unit';
const UNIT_MAX = 30;
const NUMBER = { inputMode: 'decimal', size: 6 };

/** The goal editor's "Count it in numbers" (I-04.33): a unit and a number per level. `value`: null = off. */
export default function MeasureFields({ value, onChange, validation }) {
  const { t } = useTranslation('canvas');
  const set = (key) => (event) => onChange({ ...value, [key]: event.target.value });
  const field = (key, label, props) => {
    const id = `measure-${key}`;
    return (
      <div key={key} className="flex-fill">
        <Form.Label htmlFor={id} className="mb-1">{label}</Form.Label>
        <Form.Control id={id} value={value[key]} onChange={set(key)} isInvalid={validation.invalid(id)} {...validation.fieldProps(id)} {...props} />
        <FieldError id={validation.errorId(id)}>{validation.messageFor(id)}</FieldError>
      </div>
    );
  };
  return (
    <div className="my-3">
      <Form.Check type="checkbox" id="measure-switch" checked={!!value} label={t('measure.toggle')} aria-describedby="measure-help"
        onChange={(event) => onChange(event.target.checked ? { unit: '', min: '', mid: '', max: '' } : null)} />
      <Form.Text id="measure-help" muted>{t('measure.help')}</Form.Text>
      {value && (
        <>
          <div className="mt-2">{field(UNIT, t('measure.unit'), { maxLength: UNIT_MAX, placeholder: t('measure.unit_placeholder') })}</div>
          <div className="d-flex flex-wrap gap-2 mt-2">
            {LEVELS.map((level) => field(level, t(`target.${level}`), NUMBER))}
          </div>
        </>
      )}
    </div>
  );
}
