// Google Calendar REST calls made with the user's own OAuth token (the action editor's "Add to my Google Calendar").
// Not our API, so not under util/api/; transport code like client.js (CONVENTIONS: raw fetch).

export const addGoogleCalendarEvent = (accessToken, calendarId, event, sendNotification, successCallback, errorCallback) => {
  fetch(`https://www.googleapis.com/calendar/v3/calendars/${calendarId}/events?sendUpdates=${sendNotification ? "all" : "none"}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json"
    },
    body: JSON.stringify(event)
  })
  .then((response) => {
    if (!response.ok) {
      return response.json().then(errorInfo => Promise.reject(errorInfo));
    }
    return response.json();
  })
  .then(() => {
    successCallback();
  })
  .catch(error => {
    if (error.error) {
      errorCallback(error.error);
    } else {
      errorCallback();
    }
  });
};

export const getGoogleCalendars = (accessToken, successCallback, errorCallback) => {
  fetch('https://www.googleapis.com/calendar/v3/users/me/calendarList', {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    }
  })
  .then((response) => response.json())
  .then((data) => {
    const calendars = data.items?.filter((calendar) => calendar.accessRole === "owner")
      .map((calendar) => ({ id: calendar.id, name: calendar.summary }));

    successCallback(calendars);
  })
  .catch(() => errorCallback());
};
