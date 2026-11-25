import { useAuth } from '../context/AuthContext';
import Dropdown from 'react-bootstrap/Dropdown';

// react-bootstrap positions the menu itself; `fixed` keeps it visible under the fixed header (FE-14).
const POPPER_CONFIG = { strategy: 'fixed' };

function ProfileBar ({ setOpenCanvas, handleMenuClick, setOpenSettings }) {
  const { profile, logout } = useAuth();

  return (
    <Dropdown className="mobile-personal-menu personal-menu">
      <Dropdown.Toggle variant="" id="dropdown-basic" className="ms-4 profile-bar border-0">
        <i className="d-inline bi bi-person-circle" aria-hidden="true"></i>
        <div className="d-inline ms-1">{profile.name}</div>
      </Dropdown.Toggle>
      <Dropdown.Menu className="p-2" popperConfig={POPPER_CONFIG}>
        <Dropdown.Item className="text-uppercase profile-bar-action my-1" onClick={() => handleMenuClick(() => setOpenCanvas(true), true)}><span><b className="bi bi-stars me-2" aria-hidden="true"></b>My CoreSync</span></Dropdown.Item>
        <Dropdown.Item className="text-uppercase profile-bar-action my-1" onClick={() => handleMenuClick(() => setOpenSettings(true))}><span><b className="bi bi-gear-fill me-2" aria-hidden="true"></b>Settings</span></Dropdown.Item>
        <Dropdown.Item className="text-uppercase profile-bar-action my-1" onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false)), true)}><span><b className="bi bi-door-open-fill me-2" aria-hidden="true"></b>Logout</span></Dropdown.Item>
        <Dropdown.Item className="text-uppercase profile-bar-action my-1" onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false), { everywhere: true }), true)}><span><b className="bi bi-phone-flip me-2" aria-hidden="true"></b>Logout everywhere</span></Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}

export default ProfileBar;
