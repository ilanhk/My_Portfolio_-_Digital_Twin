import assert from 'node:assert/strict'
import { test } from 'node:test'
import React from 'react'
import { renderToString } from 'react-dom/server'
import { Provider } from 'react-redux'
import { configureStore } from '@reduxjs/toolkit'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { createServer } from 'vite'

test('route guards restore sessions and restrict owner pages', async () => {
  const server = await createServer({ server: { middlewareMode: true, ws: false }, appType: 'custom' })
  try {
    const { default: PrivateRoute } = await server.ssrLoadModule('/src/components/Routes/PrivateRoute.tsx')
    const { default: AdminRoute } = await server.ssrLoadModule('/src/components/Routes/AdminRoute.tsx')
    const render = (Guard, isAuthenticated, user = null) => {
      const store = configureStore({
        reducer: { authReducer: () => ({ isAuthenticated, user }) },
      })
      return renderToString(
        React.createElement(Provider, { store },
          React.createElement(MemoryRouter, { initialEntries: ['/secret'] },
            React.createElement(Routes, null,
              React.createElement(Route, { element: React.createElement(Guard) },
                React.createElement(Route, { path: '/secret', element: React.createElement('p', null, 'Secret') }),
              ),
              React.createElement(Route, { path: '/login', element: React.createElement('p', null, 'Login') }),
            ),
          ),
        ),
      )
    }

    assert.match(render(PrivateRoute, false), /Checking your session/)
    assert.match(render(PrivateRoute, true), /Secret/)
    assert.match(render(AdminRoute, false), /Checking your session/)
    assert.match(render(AdminRoute, true), /Checking your session/)
    assert.match(render(AdminRoute, true, { role: 'owner' }), /Secret/)
    assert.doesNotMatch(render(AdminRoute, true, { role: 'user' }), /Secret/)
    assert.doesNotMatch(render(AdminRoute, true, { role: null }), /Secret/)
  } finally {
    await server.close()
  }
})
