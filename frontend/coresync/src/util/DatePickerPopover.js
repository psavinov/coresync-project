import Popover from 'react-bootstrap/Popover';
import { DayPicker } from 'react-day-picker';
import 'react-day-picker/dist/style.css';

function DatePickerPopover ({show, selectedDate, selectedCallback, toYear, fromDate}) {
  return (
    <Popover id="popover-basic" className="dob-popover" show={show}>
      <Popover.Body>
        <DayPicker
          mode="single"
          selected={selectedDate}
          defaultMonth={selectedDate}
          onSelect={(date) => selectedCallback(date)}
          fromDate={fromDate || new Date(1900, 0)}
          toYear={toYear || new Date().getFullYear()}
          captionLayout="dropdown"
        />
      </Popover.Body>
    </Popover>
  );
}

export default DatePickerPopover;