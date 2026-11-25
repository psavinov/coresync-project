import React, { useCallback } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { CanvasProvider } from '../context/CanvasContext';
import MyCoreSync from '../canvas/MyCoreSync';
import Settings from '../components/Settings';

/**
 * The canvas behind real URLs (I-04.01): /app, /app/values, /app/values/:valueId, /app/goals/:goalId,
 * /app/report. The URL decides which value's goals are open and whether the report is shown, so back/forward
 * and shared links work. /settings renders the settings dialog over the canvas.
 */
export default function CanvasRoute({ setOpenCanvas, settings = false }) {
  const { valueId, goalId } = useParams();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const reportOpen = pathname === '/app/report';

  const onOpenGoals = useCallback((id) => navigate(id ? `/app/values/${id}` : '/app/values'), [navigate]);
  const onReportOpenChange = useCallback((open) => navigate(open ? '/app/report' : '/app'), [navigate]);
  const closeSettings = useCallback(() => navigate('/app'), [navigate]);

  return (
    <CanvasProvider>
      <MyCoreSync
        setOpenCanvas={setOpenCanvas}
        routeValueId={valueId}
        routeGoalId={goalId}
        onOpenGoals={onOpenGoals}
        reportOpen={reportOpen}
        onReportOpenChange={onReportOpenChange}
      />
      {settings && <Settings setOpenSettings={(open) => { if (!open) closeSettings(); }} />}
    </CanvasProvider>
  );
}
