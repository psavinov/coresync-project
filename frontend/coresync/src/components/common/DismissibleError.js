import Alert from 'react-bootstrap/Alert';
import Icon from './Icon';

/** A form's error message above its fields, closed with its × button. */
export default function DismissibleError({ message, onClose }) {
  return (
    <Alert variant="danger" onClose={onClose} dismissible>
      <Icon name="frown" className="me-2" /><b>{message}</b>
    </Alert>
  );
}
