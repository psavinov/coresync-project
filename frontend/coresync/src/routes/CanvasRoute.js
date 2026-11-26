import React, { useCallback, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { useWindowSize } from '@uidotdev/usehooks';
import { CanvasProvider, useCanvas } from '../context/CanvasContext';
import MyCoreSync from '../canvas/MyCoreSync';
import Settings from '../components/Settings';
import ValuesSidebar, { readSidebarOpen, SIDEBAR_WIDTH, storeSidebarOpen } from '../components/shell/ValuesSidebar';
import BottomTabBar from '../components/shell/BottomTabBar';
import AddFab from '../components/shell/AddFab';
import EmailBanner from '../components/shell/EmailBanner';
import shellStyles from '../components/shell/Shell.module.css';
import { documentTitle, pageHeading, routeKey, useDocumentTitle } from './routeTitles';
import { useTranslation } from 'react-i18next';

const DESKTOP_MIN = 992; // Bootstrap `lg`: sidebar from here up, tab bar below

/**
 * The canvas behind real URLs (I-04.01): /app, /app/values, /app/values/:valueId, /app/goals/:goalId,
 * /app/report. The URL decides which value's goals are open and whether the report is shown, so back/forward
 * and shared links work. /settings renders the settings dialog over the canvas.
 * The app shell (I-04.02) wraps it: values sidebar on desktop, bottom tab bar and floating "+" on mobile.
 */
export default function CanvasRoute(props) {
  return (
    <CanvasProvider>
      <CanvasShell {...props} />
    </CanvasProvider>
  );
}

function CanvasShell({ setOpenCanvas, settings = false }) {
  const { valueId, goalId } = useParams();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { values, goals } = useCanvas();
  const { width } = useWindowSize();
  const { t } = useTranslation();
  const [sidebarOpen, setSidebarOpen] = useState(readSidebarOpen);
  const [addRequest, setAddRequest] = useState(null);
  const reportOpen = pathname === '/app/report';

  const onOpenGoals = useCallback((id) => navigate(id ? `/app/values/${id}` : '/app/values'), [navigate]);
  const onReportOpenChange = useCallback((open) => navigate(open ? '/app/report' : '/app'), [navigate]);
  const closeSettings = useCallback(() => navigate('/app'), [navigate]);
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
  const desktop = (width || window.innerWidth) >= DESKTOP_MIN;
  const reservedWidth = desktop ? SIDEBAR_WIDTH[sidebarOpen ? 'open' : 'closed'] : 0;

  return (
    <div className={`${shellStyles.shell} ${sidebarOpen ? shellStyles.shellSidebarOpen : ''}`}>
      <h1 className="visually-hidden">{heading}</h1>
      <ValuesSidebar values={values} activeValueId={activeValueId} open={sidebarOpen} onToggle={toggleSidebar} />
      <EmailBanner />
      <MyCoreSync
        setOpenCanvas={setOpenCanvas}
        routeValueId={valueId}
        routeGoalId={goalId}
        onOpenGoals={onOpenGoals}
        reportOpen={reportOpen}
        onReportOpenChange={onReportOpenChange}
        reservedWidth={reservedWidth}
        addRequest={addRequest}
        grid={routeKey(pathname) === 'values'}
        tree={routeKey(pathname) === 'value'}
        today={routeKey(pathname) === 'today'}
        onAdd={onAdd}
      />
      <AddFab onAdd={onAdd} />
      <BottomTabBar />
      {settings && <Settings setOpenSettings={(open) => { if (!open) closeSettings(); }} />}
    </div>
  );
}
