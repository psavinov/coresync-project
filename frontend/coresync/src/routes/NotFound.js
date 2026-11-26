import React from 'react';
import { Link } from 'react-router-dom';

/** 404 page; rendered inside the app's <main> (I-04.03). */
export default function NotFound() {
  return (
    <div className="container text-center" style={{ paddingTop: '160px', paddingBottom: '80px' }}>
      <h1 className="h2">Page not found</h1>
      <p>The page you're looking for doesn't exist or has moved.</p>
      <Link to="/" className="btn btn-primary">Go to the home page</Link>
    </div>
  );
}
