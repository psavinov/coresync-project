# Components

[`common/`](common/README.md) holds the building blocks: use them before writing a new one. The rest belongs to one area:

| Area | Files |
|------|-------|
| Page frame | [`Header.js`](Header.js), [`Footer.js`](Footer.js), [`Main.js`](Main.js), [`layout/PageHeader.js`](layout/PageHeader.js) |
| App navigation and banners | [`shell/BottomTabBar.js`](shell/BottomTabBar.js), [`shell/ValuesSidebar.js`](shell/ValuesSidebar.js), [`shell/AddFab.js`](shell/AddFab.js), [`shell/ShellBanners.js`](shell/ShellBanners.js) |
| Sign-in | [`Login.js`](Login.js), [`Signup.js`](Signup.js), [`PasswordReset.js`](PasswordReset.js), [`EmailVerification.js`](EmailVerification.js), [`reauth/ReauthDialog.js`](reauth/ReauthDialog.js) |
| Settings | [`Settings.js`](Settings.js), [`AccountSecurity.js`](AccountSecurity.js), [`TwoStepVerification.js`](TwoStepVerification.js), [`Passkeys.js`](Passkeys.js), [`NotificationSettings.js`](NotificationSettings.js), [`PushSettings.js`](PushSettings.js), [`PrivacySettings.js`](PrivacySettings.js), [`CalendarFeed.js`](CalendarFeed.js), [`ImportData.js`](ImportData.js) |
| Profile | [`profile/AvatarSetting.js`](profile/AvatarSetting.js), [`profile/CityPicker.js`](profile/CityPicker.js), [`profile/CommunitySetup.js`](profile/CommunitySetup.js) |
| Language | [`LanguageSelector.js`](LanguageSelector.js), [`LanguageSync.js`](LanguageSync.js) |
| Notifications | [`InboxPopover.js`](InboxPopover.js), [`NotificationToasts.js`](NotificationToasts.js) |
| Community | [`community/Community.js`](community/Community.js), [`community/Discover.js`](community/Discover.js), [`community/Invites.js`](community/Invites.js), [`community/Chat.js`](community/Chat.js) |
| AI coach | [`ai/TodayCoach.js`](ai/TodayCoach.js), [`ai/AiResult.js`](ai/AiResult.js), [`ai/AiSettings.js`](ai/AiSettings.js) |
| Progress | [`progress/ScoreDial.js`](progress/ScoreDial.js), [`progress/ProgressRing.js`](progress/ProgressRing.js), [`progress/TargetBar.js`](progress/TargetBar.js) |
| Messages and dialogs | [`feedback/FeedbackProvider.js`](feedback/FeedbackProvider.js) (toasts, confirmations) |
| Support | [`support/FeedbackDialog.js`](support/FeedbackDialog.js), [`survey/MicroSurvey.js`](survey/MicroSurvey.js) |
| Consent | [`CookieConsent.js`](CookieConsent.js), [`ReConsent.js`](ReConsent.js) |
| Landing sections | [`About.js`](About.js), [`Pricing.js`](Pricing.js), [`Contact.js`](Contact.js) |
| Staff | [`StaffLinks.js`](StaffLinks.js), [`StaffMfaBanner.js`](StaffMfaBanner.js) |

Every AI answer is shown through `AiResult`, so that it always carries its label.
