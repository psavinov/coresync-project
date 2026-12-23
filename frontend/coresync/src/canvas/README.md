# Planning screens

Where people spend most of their time. [`MyCoreSync.js`](MyCoreSync.js) is the frame around the views.

| Topic | Files |
|-------|-------|
| Today | [`TodayView.js`](TodayView.js), [`ActionItem.js`](ActionItem.js), [`EverydayActions.js`](EverydayActions.js), [`CatchUp.js`](CatchUp.js), [`QuickAdd.js`](QuickAdd.js), [`SkipReason.js`](SkipReason.js) |
| Values | [`ValuesGrid.js`](ValuesGrid.js), [`ValueEditor.js`](ValueEditor.js), [`ValueCatalogue.js`](ValueCatalogue.js) |
| Goals | [`GoalTree.js`](GoalTree.js), [`GoalDetail.js`](GoalDetail.js), [`GoalEditor.js`](GoalEditor.js), [`MeasureFields.js`](MeasureFields.js), [`goalMeasure.js`](goalMeasure.js) |
| Actions | [`ActionEditor.js`](ActionEditor.js), [`WeekdayPicker.js`](WeekdayPicker.js), [`repeatRules.js`](repeatRules.js), [`EndedActions.js`](EndedActions.js), [`PauseForm.js`](PauseForm.js), [`PauseEverything.js`](PauseEverything.js) |
| Ideas | [`ActionSuggestions.js`](ActionSuggestions.js), [`GoalInspiration.js`](GoalInspiration.js), [`GoalSharpen.js`](GoalSharpen.js) |
| First visit | [`OnboardingWizard.js`](OnboardingWizard.js) |
| Map | [`MapView.js`](MapView.js) |
| Reordering | [`useSortableGrid.js`](useSortableGrid.js) |

The data comes from [`frontend/coresync/src/context/CanvasContext.js`](../context/CanvasContext.js). Check-ins also work offline:
[how](../../../../docs/pwa-offline-check-ins.md).
