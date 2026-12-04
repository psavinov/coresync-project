import React, { useCallback, useState } from 'react';
import { Navigate, useLocation, useNavigate, useParams } from 'react-router-dom';
import { CanvasProvider, useCanvas } from '../context/CanvasContext';
import MyCoreSync from '../canvas/MyCoreSync';
import Settings, { resolveSettingsTab } from '../components/Settings';
import ValuesSidebar, { readSidebarOpen, storeSidebarOpen } from '../components/shell/ValuesSidebar';
import BottomTabBar from '../components/shell/BottomTabBar';
import AddFab from '../components/shell/AddFab';
import EmailBanner from '../components/shell/EmailBanner';
import OfflineBanner from '../components/shell/OfflineBanner';
import InstallPrompt from '../components/shell/InstallPrompt';
import MicroSurvey from '../components/survey/MicroSurvey';
import shellStyles from '../components/shell/Shell.module.css';
import { documentTitle, pageHeading, routeKey, useDocumentTitle } from './routeTitles';
import { useTranslation } from 'react-i18next';
import { FLAGS, useFlag } from '../context/useFlag';


/**
 * The canvas behind real URLs (I-04.01): /app, /app/values, /app/values/:valueId, /app/goals/:goalId,
 * /app/report. The URL decides which value's goals are open and whether the report is shown, so back/forward
 * and shared links work.  /settings renders the settings dialog over the canvas.
 * The app shell (I-04.02) wraps it: values sidebar on desktop, bottom tab bar and floating "+" on mobile.
 */
export default function CanvasRoute(props) {
  return (
    <CanvasProvider>
      <CanvasShell {...props} />
    </CanvasProvider>
  );
}

function CanvasShell({ settings = false }) {
  const { valueId, goalId } = useParams();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { values, goals } = useCanvas();
  const { t } = useTranslation();
  const [sidebarOpen, setSidebarOpen] = useState(readSidebarOpen);
  const [addRequest, setAddRequest] = useState(null);
  const reportOpen = pathname === '/app/report';
  const mapOn = useFlag(FLAGS.CANVAS_MAP, true) !== false;
  const reportV2 = useFlag(FLAGS.REPORT_V2, true) !== false;

  const closeSettings = useCallback(() => navigate('/app'), [navigate]);
  // I-05.16: /settings/<tab> deep links; old or unknown tab names are rewritten to the canonical one.
  const settingsTabRaw = settings ? pathname.split('/')[2] || '' : '';
  const settingsTab = resolveSettingsTab(settingsTabRaw);
  const openSettingsTab = useCallback((tab) => navigate(`/settings/${tab}`, { replace: true }), [navigate]);
  const toggleSidebar = useCallback((open) => { setSidebarOpen(open); storeSidebarOpen(open); }, []);
  // A fresh object each tap, so tapping "+" twice opens the editor twice.
  const onAdd = useCallback((kind) => setAddRequest({ kind }), []);

  const routeGoal = goalId ? goals.find((goal) => goal._id === goalId) : null;
  const activeValueId = valueId || routeGoal?.value_id || null;
  // One h1 per route (I-04.03); value and goal pages are named after the item, and title the document too.
  const items = { value: values.find((value) => value._id === valueId), goal: routeGoal };
  const heading = pageHeading(pathname, items, t);
  const detail = ['value', 'goal'].includes(routeKey(pathname));
  useDocumentTitle(detail ? documentTitle(pathname, items, t) : null);

  // I-14.09 kill switches: a flag turned off sends its pages back to the old path.
  if (settings && settingsTabRaw !== settingsTab) return <Navigate to={`/settings/${settingsTab}`} replace />;
  if (!mapOn && pathname === '/app/map') return <Navigate to="/app/values" replace />;
  if (!reportV2 && (pathname === '/app/review' || pathname === '/app/report/history')) {
    return <Navigate to="/app/report" replace />;
  }

  return (
    <div className={`${shellStyles.shell} ${sidebarOpen ? shellStyles.shellSidebarOpen : ''}`}>
      <h1 className="visually-hidden">{heading}</h1>
      <ValuesSidebar values={values} goals={goals} activeValueId={activeValueId} activeGoalId={goalId} open={sidebarOpen} onToggle={toggleSidebar} />
      <EmailBanner />
      <OfflineBanner />
      <InstallPrompt />
      {pathname !== '/app/review' && <MicroSurvey context="app" />}
      <MyCoreSync
        routeValueId={valueId}
        routeGoalId={goalId}
        reportOpen={reportOpen}
        reportHistory={pathname === '/app/report/history'}
        review={pathname === '/app/review'}
        map={pathname === '/app/map'}
        welcome={routeKey(pathname) === 'welcome'}
        addRequest={addRequest}
        grid={routeKey(pathname) === 'values'}
        tree={routeKey(pathname) === 'value'}
        today={routeKey(pathname) === 'today'}
        onAdd={onAdd}
      />
      <AddFab onAdd={onAdd} />
      <BottomTabBar />
      {settings && <Settings tab={settingsTab} onTabChange={openSettingsTab}
        setOpenSettings={(open) => { if (!open) closeSettings(); }} />}
    </div>
  );
}
