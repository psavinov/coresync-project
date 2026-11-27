import { useAuth } from '../context/AuthContext';
import Dropdown from 'react-bootstrap/Dropdown';
import { useTranslation } from 'react-i18next';
import Icon from './common/Icon';
import styles from './ProfileBar.module.css';

// B-007: default (absolute) positioning, so the first open is placed like every later one — the old
// `strategy: 'fixed'` measured the still-hidden menu and put it near the top-left corner on the first click. The header
// is fixed itself, so the menu stays under it when the page scrolls. No flip: in the short mobile nav panel Popper
// would otherwise open the menu upwards, over the nav links.
export const POPPER_CONFIG = { modifiers: [{ name: 'flip', enabled: false }] };

function ProfileBar ({ setOpenCanvas, handleMenuClick, setOpenSettings }) {
  const { profile, logout } = useAuth();
  const { t } = useTranslation('auth');

  return (
    <Dropdown className="mobile-personal-menu personal-menu" align="end">
      <Dropdown.Toggle variant="" id="dropdown-basic" className={`ms-4 ${styles.profileBar} border-0`}>
        <Icon name="user" className="d-inline" />
        <div className="d-inline ms-1">{profile.name}</div>
      </Dropdown.Toggle>
      <Dropdown.Menu className="p-2" popperConfig={POPPER_CONFIG}>
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => setOpenCanvas(true), true)}><span><Icon name="sparkles" className="me-2" />{t('profile_menu.my_coresync')}</span></Dropdown.Item>
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => setOpenSettings(true))}><span><Icon name="settings" className="me-2" />{t('profile_menu.settings')}</span></Dropdown.Item>
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false)), true)}><span><Icon name="logout" className="me-2" />{t('profile_menu.log_out')}</span></Dropdown.Item>
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false), { everywhere: true }), true)}><span><Icon name="devices" className="me-2" />{t('profile_menu.log_out_everywhere')}</span></Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}

export default ProfileBar;
