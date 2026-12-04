import { useAuth } from '../context/AuthContext';
import Dropdown from 'react-bootstrap/Dropdown';
import { useTranslation } from 'react-i18next';
import { Link, useInRouterContext } from 'react-router-dom';
import Icon from './common/Icon';
import Avatar from './common/Avatar';
import { useWhatsNew, WHATS_NEW_PATH } from '../whatsnew';
import { helpPath } from '../help/pages';
import styles from './ProfileBar.module.css';

// B-007: default (absolute) positioning, so the first open is placed like every later one — the old
// `strategy: 'fixed'` measured the still-hidden menu and put it near the top-left corner on the first click. The header
// is fixed itself, so the menu stays under it when the page scrolls. No flip: in the short mobile nav panel Popper
// would otherwise open the menu upwards, over the nav links.
export const POPPER_CONFIG = { modifiers: [{ name: 'flip', enabled: false }] };

// I-14.12: the help menu: help center, then the feedback widget (FeedbackDialog) preset to each kind.
const FEEDBACK_ITEMS = [
  { type: 'feedback', icon: 'smile' }, { type: 'bug', icon: 'alert' }, { type: 'feature', icon: 'flag' },
];

function ProfileBar ({ setOpenCanvas, handleMenuClick, setOpenSettings, onFeedback }) {
  const { profile, logout } = useAuth();
  const { t } = useTranslation('auth');
  const { t: tc } = useTranslation();
  const inRouter = useInRouterContext();   // Header also renders outside the router (landing tests)
  const { unseen } = useWhatsNew();   // I-14.15: a dot until the new release notes are opened

  return (
    <Dropdown className="mobile-personal-menu personal-menu text-uppercase" align="end">
      <Dropdown.Toggle variant="" id="dropdown-basic" className={`ms-4 ${styles.profileBar} border-0`}>
        <Avatar seed={profile._id} color={profile.avatar_color} imageUrl={profile.avatar_url} size={24} className="align-middle" />
        <div className="d-inline ms-1">{profile.name}</div>
        {unseen && <span className={styles.newDot} role="img" aria-label={tc('whats_new.badge')} />}
      </Dropdown.Toggle>
      <Dropdown.Menu className="p-2" popperConfig={POPPER_CONFIG}>
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => setOpenCanvas(true), true)}><span><Icon name="sparkles" className="me-2" />{t('profile_menu.my_coresync')}</span></Dropdown.Item>
        <Dropdown.Item {...(inRouter ? { as: Link, to: WHATS_NEW_PATH } : { href: WHATS_NEW_PATH })} className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => {}, true)}><span><Icon name="sparkles" className="me-2" />{tc('whats_new.menu')}{unseen && <span className={`${styles.newDot} ms-2`} aria-hidden="true" />}</span></Dropdown.Item>
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => setOpenSettings(true))}><span><Icon name="settings" className="me-2" />{t('profile_menu.settings')}</span></Dropdown.Item>
        <Dropdown.Divider />
        <Dropdown.Header>{tc('support.menu')}</Dropdown.Header>
        <Dropdown.Item {...(inRouter ? { as: Link, to: helpPath() } : { href: helpPath() })} className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => {}, true)}><span><Icon name="help" className="me-2" />{tc('support.help_center')}</span></Dropdown.Item>
        {onFeedback && FEEDBACK_ITEMS.map(({ type, icon }) => (
          <Dropdown.Item key={type} className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => onFeedback(type), true)}><span><Icon name={icon} className="me-2" />{tc(`support.menu_item.${type}`)}</span></Dropdown.Item>
        ))}
        <Dropdown.Divider />
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false)), true)}><span><Icon name="logout" className="me-2" />{t('profile_menu.log_out')}</span></Dropdown.Item>
        <Dropdown.Item className={`text-uppercase ${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false), { everywhere: true }), true)}><span><Icon name="devices" className="me-2" />{t('profile_menu.log_out_everywhere')}</span></Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}

export default ProfileBar;
