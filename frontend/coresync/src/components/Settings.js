import { useAuth } from '../context/AuthContext';
import AccountSecurity from './AccountSecurity';
import PrivacySettings from './PrivacySettings';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { useState } from 'react';
import clone from 'lodash/clone';
import { formatIsoDay, toApiDate, toDate } from '../util/dates';
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import DatePickerPopover from '../util/DatePickerPopover';
import Form from 'react-bootstrap/Form';
import Tabs from 'react-bootstrap/Tabs';
import Tab from 'react-bootstrap/Tab';
import InputGroup from 'react-bootstrap/InputGroup';
import Tooltip from 'react-bootstrap/Tooltip';
import DialogShell from './common/DialogShell';
import Icon from './common/Icon';

// Only these fields are sent on save (FE-11); token, _id, source, dates are server-owned.
export const EDITABLE_FIELDS = ['name', 'email', 'date_of_birth', 'subscribed_to_news', 'gender', 'age_range', 'location'];

export function placeFromAddress(address = {}) {
  const place = address.city || address.town || address.village || address.municipality || address.county || address.state;
  return [place, address.country].filter(Boolean).join(', ');
}

function Settings ({setOpenSettings}) {
  const { profile, updateProfile } = useAuth();
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [updatedProfile, setUpdatedProfile] = useState(clone(profile));
  const [openDatePicker, setOpenDatePicker] = useState(false);
  const [section, setSection] = useState("general");

  const getAddressFromCoordinates = async (latitude, longitude) => {
    try {
      const response = await fetch(`https://nominatim.openstreetmap.org/reverse?lat=${latitude}&lon=${longitude}&format=json`);
      if (!response.ok) {
        throw new Error('Network response was not ok');
      }
      const data = await response.json();
      const location = placeFromAddress(data.address);
      if (!location) {
        throw new Error('No address found');
      }
      setUpdatedProfile((current) => ({ ...current, location }));
      setLoading(false);
    } catch (error) {
      setErrorMessage('Error retrieving address');
      setLoading(false);
    }
  };

  const handleGetLocation = () => {
    if (navigator.geolocation) {
      setLoading(true);
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const { latitude, longitude } = position.coords;
          getAddressFromCoordinates(latitude, longitude);
        },
        (error) => {
          setErrorMessage(error.message);
          setLoading(false);
        }
      );
    } else {
      setErrorMessage('Geolocation is not supported by this browser.');
    }
  };

  const handleSave = () => {
    setLoading(true);
    const update = Object.fromEntries(EDITABLE_FIELDS.map((field) => [field, updatedProfile[field] ?? null]));
    updateProfile(profile._id, profile.token, update, () => {
      setSuccessMessage(update.email !== profile.email
        ? "Profile updated successfully. Your new email address will need to be verified."
        : "Profile updated successfully.");
      setLoading(false);
    }, (error) => {
      setLoading(false);
      setErrorMessage(error?.message || "Unable to update profile, please try again later.")
    }
  )};

  const dobPopover = DatePickerPopover({
    show: openDatePicker,
    selectedDate: toDate(updatedProfile.date_of_birth) || undefined,
    selectedCallback: (date) => {
      setUpdatedProfile({
        ...updatedProfile,
        date_of_birth: toApiDate(date)
      });
      setOpenDatePicker(false);
    }
  });

  return (
    <DialogShell className="settings-modal" onClose={loading ? undefined : () => setOpenSettings(false)} labelledBy="settings-title">
      <Modal.Dialog centered={true} fullscreen="sm-down">
      {loading && (
          <div className="spinner-overlay d-flex">
            <Spinner animation="border" role="status" className="loading-spinner">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        )}
        <Modal.Header closeButton={!loading} onHide={() => setOpenSettings(false)}>
          <Modal.Title as="h2" id="settings-title" className="h4">{profile.name}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
              {errorMessage && (
              <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                  <Icon name="frown" className="me-2 mb-2" /><b>{errorMessage}</b>
              </Alert>
              )}

              {successMessage && (
              <Alert variant="success" onClose={() => setSuccessMessage('')} dismissible>
                  <Icon name="smile" className="me-2 mb-2" /><b>{successMessage}</b>
              </Alert>
              )}

              <Tabs
                id="settings-tabs"
                activeKey={section}
                onSelect={(selectedSection) => setSection(selectedSection)}
                className="mb-3 d-flex justify-content-center w-100"
                variant="pills"
                justify
                >
                  <Tab className="text-black" eventKey="general" title="General">
                    <div className="mb-3">
                        <label htmlFor="username" className="form-label">Name</label>
                        <input id="username" type="text" className="form-control" placeholder="Name" value={updatedProfile.name || ''} onChange={(event) => setUpdatedProfile({
                          ...updatedProfile,
                          name: event.target.value
                        })} />
                        <Form.Text className="fw-light helper-text" id="nameHelpBlock" muted>
                          This name will appear in your CoreSync reports.
                        </Form.Text>
                      </div>


                      <div className="mb-3">
                        <label htmlFor="email" className="form-label">Email address</label>
                        <input id="email" type="email" className="form-control" placeholder="Email" value={updatedProfile.email || ''} onChange={(event) => setUpdatedProfile({
                          ...updatedProfile,
                          email: event.target.value
                        })} />
                        <Form.Text className="fw-light helper-text" id="emailHelpBlock" muted>
                          You will use your email address to log in unless you're logging in with a social account.
                        </Form.Text>
                      </div>

                      <div className="mb-3">
                        <label htmlFor="dob" className="form-label">Date of birth</label>
                        <OverlayTrigger trigger="click" placement="bottom" overlay={dobPopover} show={openDatePicker}>
                          <input id="dob" type="text" className="form-control" placeholder="Date of birth" value={formatIsoDay(updatedProfile.date_of_birth)} onClick={() => setOpenDatePicker(true)} readOnly={true}/>
                        </OverlayTrigger>
                        <Form.Text className="fw-light helper-text" id="dobHelpBlock" muted>
                          We will take your date of birth into account when analyzing your data for the most accurate CoreSync report.
                        </Form.Text>
                      </div>

                      <div className="mb-3">
                        <Form.Check // prettier-ignore
                          type="switch"
                          id="custom-switch"
                          className="mt-3"
                          checked={!!updatedProfile.subscribed_to_news}
                          label="Subscribe to the latest project news"
                          onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            subscribed_to_news: event.target.checked
                          })}
                        />
                        <Form.Text className="fw-light helper-text" id="dobHelpBlock" muted>
                          Don't worry, we aren't going to spam you. We'll only send you the most important updates.
                        </Form.Text>
                    </div>
                  </Tab>
                  <Tab className="text-black text-justify" eventKey="social" title="Social">
                    <Form.Group className="mb-3" controlId="genderSelector">
                      <Form.Label>Gender</Form.Label>
                      <Form.Select value={updatedProfile.gender || ""} onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            gender: event.target.value
                          })}
                      >
                        <option value="">Select your gender</option>
                        <option value="male">Male</option>
                        <option value="female">Female</option>
                        <option value="other">Other</option>
                        <option value="preferNotToSay">Prefer not to say</option>
                      </Form.Select>
                      <Form.Text className="fw-light helper-text" id="genderHelpBlock" muted>
                          We are not going to share your gender with anyone without your explicit permission. We will use it to provide you with the most accurate CoreSync report.
                      </Form.Text>
                    </Form.Group>
                    <InputGroup className="mb-3">
                        <Form.Control
                          placeholder="Your location (city, country)..."
                          aria-label="User's location"
                          value={updatedProfile.location || ''}
                          onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            location: event.target.value
                          })}
                        />
                      <InputGroup.Text>
                        <OverlayTrigger delay={250} overlay={<Tooltip id="locate_me_tt">Locate me</Tooltip>}>
                          <Button variant="light" size="sm" onClick={handleGetLocation} disabled={loading} aria-label="Use my current location" title="Use my current location">
                            <Icon name="location" />
                          </Button>
                        </OverlayTrigger>
                      </InputGroup.Text>
                      <Form.Text className="fw-light helper-text" id="locationHelpBlock" muted>
                          Setting your location (city, country) will help us to find like-minded people in your area, please ignore this section if you don't want to share your location.
                          "Locate me" asks your browser for your position and sends the coordinates to OpenStreetMap (Nominatim) to look up your city.
                      </Form.Text>
                    </InputGroup>
                      <Form.Group controlId="ageRangeSelect">
                        <Form.Label>Age Range</Form.Label>
                        <Form.Select value={updatedProfile.age_range || ""} onChange={(event) => setUpdatedProfile({
                            ...updatedProfile,
                            age_range: event.target.value
                          })}>
                          <option value="">Select an age range</option>
                          <option value="0-17">0-17</option>
                          <option value="18-24">18-24</option>
                          <option value="25-34">25-34</option>
                          <option value="35-44">35-44</option>
                          <option value="45-54">45-54</option>
                          <option value="55-64">55-64</option>
                          <option value="65+">65+</option>
                        </Form.Select>
                      </Form.Group>
                  </Tab>
                  <Tab eventKey="privacy" title="Privacy" mountOnEnter>
                    <PrivacySettings />
                  </Tab>
                  <Tab eventKey="security" title="Security" mountOnEnter>
                    <AccountSecurity />
                  </Tab>
              </Tabs>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setOpenSettings(false)} disabled={loading}>Close</Button>
          <Button variant="primary" onClick={handleSave} disabled={loading}>Save</Button>
        </Modal.Footer>
      </Modal.Dialog>
    </DialogShell>

  )
}

export default Settings;