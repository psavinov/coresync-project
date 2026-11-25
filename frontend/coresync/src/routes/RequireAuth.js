import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from '../context/AuthContext';

/** Guards /app/* and /settings/* (I-04.01): waits for session restore, else back to the landing page with login open. */
export default function RequireAuth({ children }) {
  const { profile, initializing } = useAuth();
  const location = useLocation();
  if (initializing) {
    return (
      <div className="d-flex justify-content-center align-items-center vh-100" role="status">
        <Spinner animation="border" /><span className="visually-hidden">Loading…</span>
      </div>
    );
  }
  if (!profile) return <Navigate to="/" replace state={{ login: true, from: location.pathname }} />;
  return children;
}
