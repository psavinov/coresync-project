import React, { lazy, Suspense, useCallback, useEffect, useState } from 'react';
import { Navigate, useLocation, useNavigate, useParams } from 'react-router-dom';
import { CanvasProvider, useCanvas } from '../context/CanvasContext';
import MyCoreSync from '../canvas/MyCoreSync';
import Settings, { resolveSettingsTab } from '../components/Settings';
import ValuesSidebar, { readSidebarOpen, storeSidebarOpen } from '../components/shell/ValuesSidebar';
import BottomTabBar from '../components/shell/BottomTabBar';
import AddFab from '../components/shell/AddFab';
import ShellBanners from '../components/shell/ShellBanners';
import shellStyles from '../components/shell/Shell.module.css';
import canvasStyles from '../canvas/canvas.module.css';
import { documentTitle, pageHeading, routeKey, useDocumentTitle } from './routeTitles';
import { useTranslation } from 'react-i18next';
import { FLAGS, useFlag } from '../context/useFlag';
import { useAuth } from '../context/AuthContext';
import { PageHeadingLevel } from '../components/layout/PageHeader';

const Community = lazy(() => import('../components/community/Community'));


/**
 * The canvas behind real URLs (I-04.01): /app, /app/values, /app/values/:valueId, /app/goals/:goalId,
 * /app/report. The URL decides which value's goals are open and whether the report is shown, so back/forward
 * and shared links work.  /settings renders the settings dialog over the canvas.
 * The app shell (I-04.02) wraps it: values sidebar on desktop, bottom tab bar and floating "+" on mobile.
 */
/** RP-05: /app/report/:reportId/recap shows the recap, not the saved report. */
function savedReportIds(pathname, reportId) {
  if (!reportId) return { snapshot: null, recap: null };
  return pathname.endsWith('/recap') ? { snapshot: null, recap: reportId } : { snapshot: reportId, recap: null };
}

export default function CanvasRoute(props) {
  return (
    <CanvasProvider>
      <CanvasShell {...props} />
    </CanvasProvider>
  );
}

/** DS-15: pages show their own h1 in a PageHeader; under the Settings dialog they drop to h2 and the route keeps
 *  a hidden h1 here. */
function PageLevel({ settings, heading, children }) {
  return (
    <PageHeadingLevel.Provider value={settings ? 2 : 1}>
      {settings && <h1 className="visually-hidden">{heading}</h1>}
      {children}
    </PageHeadingLevel.Provider>
  );
}

function CanvasShell({ settings = false, community = false }) {
  const { valueId, goalId, reportId } = useParams();
  const { pathname, search, state: locationState } = useLocation();
  const navigate = useNavigate();
  const { values, goals, getValues, getGoals } = useCanvas();
  const { profile } = useAuth();
  const { t } = useTranslation('common');
  const [sidebarOpen, setSidebarOpen] = useState(readSidebarOpen);
  const [addRequest, setAddRequest] = useState(null);
  const reportOpen = pathname === '/app/report';
  const reportIds = savedReportIds(pathname, reportId);
  const mapOn = useFlag(FLAGS.CANVAS_MAP, true) !== false;
  const reportV2 = useFlag(FLAGS.REPORT_V2, true) !== false;
  const social = useFlag(FLAGS.SOCIAL, null);   // null while flags load: don't redirect a deep link yet
  // B-047: Community doesn't mount the canvas, which loads the lists; load them here for the values sidebar.
  const userId = profile?._id;
  useEffect(() => {
    if (!community || !userId || !profile?.token) return;
    getValues(userId, profile.token, () => {}, () => {});
    getGoals(userId, profile.token, () => {}, () => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [community, userId, getValues, getGoals]);

  const closeSettings = useCallback(() => navigate('/app'), [navigate]);
  // I-05.16: /settings/<tab> deep links; old or unknown tab names are rewritten to the canonical one.
  const settingsTabRaw = settings ? pathname.split('/')[2] || '' : '';
  const settingsTab = resolveSettingsTab(settingsTabRaw);
  const openSettingsTab = useCallback((tab) => navigate(`/settings/${tab}`, { replace: true }), [navigate]);
  const toggleSidebar = useCallback((open) => { setSidebarOpen(open); storeSidebarOpen(open); }, []);
  // A fresh object each tap, so tapping "+" twice opens the editor twice.
  const onAdd = useCallback((kind) => setAddRequest({ kind }), []);
  const onAddHandled = useCallback(() => setAddRequest(null), []);   // B-042: never replayed on a remount

  const routeGoal = goalId ? goals.find((goal) => goal._id === goalId) : null;
  const activeValueId = valueId || routeGoal?.value_id || null;
  // One h1 per route (I-04.03); value and goal pages are named after the item, and title the document too.
  const items = { value: values.find((value) => value._id === valueId), goal: routeGoal };
  const heading = pageHeading(pathname, items, t);
  const detail = ['value', 'goal'].includes(routeKey(pathname));
  useDocumentTitle(detail ? documentTitle(pathname, items, t) : null);

  // I-14.09 kill switches: a flag turned off sends its pages back to the old path.
  // B-081: an old tab name keeps its query (e.g. ?setup=mfa) on the way to the new one.
  // DS-14: a bare /settings remembers it was bare, so phones open on the section list rather than Profile.
  if (settings && settingsTabRaw !== settingsTab) {
    return <Navigate to={`/settings/${settingsTab}${search}`} replace state={settingsTabRaw ? undefined : { settingsList: true }} />;
  }
  if (!mapOn && pathname === '/app/map') return <Navigate to="/app/values" replace />;
  if (community && social !== null && social !== true) return <Navigate to="/app" replace />;
  if (!reportV2 && (pathname === '/app/review' || (pathname.startsWith('/app/report/') && pathname !== '/app/report/'))) {
    return <Navigate to="/app/report" replace />;
  }

  return (
    <PageLevel settings={settings} heading={heading}>
    <div className={`${shellStyles.shell} ${sidebarOpen ? shellStyles.shellSidebarOpen : ''}`}>
      <ValuesSidebar values={values} goals={goals} activeValueId={activeValueId} activeGoalId={goalId} open={sidebarOpen} onToggle={toggleSidebar} />
      {community ? (
        // B-047: the canvas's own frame, so Community keeps clear of the fixed header, the sidebar and the tab bar.
        <section className={canvasStyles.canvas} data-testid="community-page">
          <div className={canvasStyles.canvasContainer}>
            <ShellBanners survey={false} />
            <div className="container py-3 text-start">
              {social === true && <Suspense fallback={null}><Community /></Suspense>}
            </div>
          </div>
        </section>
      ) : <MyCoreSync
        routeValueId={valueId}
        routeGoalId={goalId}
        reportOpen={reportOpen}
        reportHistory={pathname === '/app/report/history'}
        reportCompare={pathname === '/app/report/compare'}
        reportSnapshotId={reportIds.snapshot}
        reportRecapId={reportIds.recap}
        review={pathname === '/app/review'}
        map={pathname === '/app/map'}
        welcome={routeKey(pathname) === 'welcome'}
        addRequest={addRequest}
        onAddHandled={onAddHandled}
        grid={routeKey(pathname) === 'values'}
        tree={routeKey(pathname) === 'value'}
        today={routeKey(pathname) === 'today'}
        onAdd={onAdd}
      />}
      {!community && <AddFab onAdd={onAdd} />}
      <BottomTabBar />
      {settings && <Settings tab={settingsTab} sectionLinked={!locationState?.settingsList} onTabChange={openSettingsTab}
        setOpenSettings={(open) => { if (!open) closeSettings(); }} />}
    </div>
    </PageLevel>
  );
}
