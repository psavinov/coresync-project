import { useAuth } from '../context/AuthContext';
import Dropdown from 'react-bootstrap/Dropdown';
import { useTranslation } from 'react-i18next';
import { Link, useInRouterContext } from 'react-router-dom';
import Icon from './common/Icon';
import Avatar from './common/Avatar';
import { useWhatsNew, WHATS_NEW_PATH } from '../whatsnew';
import { helpPath } from '../help/pages';
import { useUpgrade } from '../billing/useUpgrade';
import { useSalesOpen } from '../billing/useSalesOpen';
import styles from './ProfileBar.module.css';

// B-007: default (absolute) positioning, so the first open is placed like every later one — the old
// `strategy: 'fixed'` measured the still-hidden menu and put it near the top-left corner on the first click. The header
// is fixed itself, so the menu stays under it when the page scrolls. No flip: in the short mobile nav panel Popper
// would otherwise open the menu upwards, over the nav links.
export const POPPER_CONFIG = { modifiers: [{ name: 'flip', enabled: false }] };

// B-107: in the mobile nav sheet the menu doesn't hang under the name, inside the sheet's scroll area (it made the
// sheet scroll and stayed below the fold); it opens on top of the sheet instead. An align breakpoint turns Popper off
// (react-bootstrap marks the menu `data-bs-popper="static"`), so `.sheet-menu` places it.
export const SHEET_ALIGN = { lg: 'end' };

// I-14.12: the help menu: help center, then the feedback widget (FeedbackDialog) preset to each kind.
const FEEDBACK_ITEMS = [
  { type: 'feedback', icon: 'smile' }, { type: 'bug', icon: 'alert' }, { type: 'feature', icon: 'flag' },
];

function ProfileBar ({ setOpenCanvas, handleMenuClick, setOpenSettings, onFeedback, inSheet = false }) {
  const { profile, logout } = useAuth();
  const { t } = useTranslation('auth');
  const inRouter = useInRouterContext();   // Header also renders outside the router (landing tests)
  const { unseen } = useWhatsNew();   // I-14.15: a dot until the new release notes are opened
  const upgrade = useUpgrade();
  const salesOpen = useSalesOpen();   // beta: "Upgrade plan" only once paid plans are on sale

  return (
    <Dropdown className="mobile-personal-menu personal-menu" align="end">
      <Dropdown.Toggle variant="" id="dropdown-basic" className={`ms-lg-4 ${styles.profileBar} border-0`}>
        <Avatar seed={profile._id} color={profile.avatar_color} imageUrl={profile.avatar_url} size={24} className="align-middle" />
        <div className="d-inline ms-1">{profile.name}</div>
        {unseen && <span className={styles.newDot} role="img" aria-label={t('common:whats_new.badge')} />}
      </Dropdown.Toggle>
      <Dropdown.Menu className={`p-2 ${inSheet ? styles.sheetMenu : ''}`}
        {...(inSheet ? { align: SHEET_ALIGN } : { popperConfig: POPPER_CONFIG })}>
        {upgrade && (
          <>
            <Dropdown.Header>{t('common:upgrade.plan_label', { plan: upgrade.planName })}</Dropdown.Header>
            {(!upgrade.free || salesOpen) && <Dropdown.Item {...(inRouter ? { as: Link, to: upgrade.to } : { href: upgrade.to })} data-testid="menu-plan"
              className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => {}, true)}>
              <span><Icon name={upgrade.free ? 'sparkles' : 'settings'} className="me-2" />
                {t(upgrade.free ? 'common:upgrade.menu' : 'common:upgrade.manage')}</span>
            </Dropdown.Item>}
            <Dropdown.Divider />
          </>
        )}
        <Dropdown.Item className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => setOpenCanvas(true), true)}><span><Icon name="sparkles" className="me-2" />{t('profile_menu.my_coresync')}</span></Dropdown.Item>
        <Dropdown.Item {...(inRouter ? { as: Link, to: WHATS_NEW_PATH } : { href: WHATS_NEW_PATH })} className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => {}, true)}><span><Icon name="sparkles" className="me-2" />{t('common:whats_new.menu')}{unseen && <span className={`${styles.newDot} ms-2`} aria-hidden="true" />}</span></Dropdown.Item>
        <Dropdown.Item className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => setOpenSettings(true))}><span><Icon name="settings" className="me-2" />{t('profile_menu.settings')}</span></Dropdown.Item>
        <Dropdown.Divider />
        <Dropdown.Header>{t('common:support.menu')}</Dropdown.Header>
        <Dropdown.Item {...(inRouter ? { as: Link, to: helpPath() } : { href: helpPath() })} className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => {}, true)}><span><Icon name="help" className="me-2" />{t('common:support.help_center')}</span></Dropdown.Item>
        {onFeedback && FEEDBACK_ITEMS.map(({ type, icon }) => (
          <Dropdown.Item key={type} className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => onFeedback(type), true)}><span><Icon name={icon} className="me-2" />{t(`common:support.menu_item.${type}`)}</span></Dropdown.Item>
        ))}
        <Dropdown.Divider />
        <Dropdown.Item className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false)), true)}><span><Icon name="logout" className="me-2" />{t('profile_menu.log_out')}</span></Dropdown.Item>
        <Dropdown.Item className={`${styles.profileBarAction} my-1`} onClick={() => handleMenuClick(() => logout(() => setOpenCanvas(false), { everywhere: true }), true)}><span><Icon name="devices" className="me-2" />{t('profile_menu.log_out_everywhere')}</span></Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}

export default ProfileBar;
