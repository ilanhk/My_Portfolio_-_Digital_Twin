import assert from 'node:assert/strict'
import { test } from 'node:test'
import React from 'react'
import { renderToString } from 'react-dom/server'
import { Provider } from 'react-redux'
import { configureStore } from '@reduxjs/toolkit'
import { MemoryRouter } from 'react-router-dom'
import { createServer } from 'vite'

test('header shows login or user initials based on authentication', async () => {
  const server = await createServer({ server: { middlewareMode: true, ws: false }, appType: 'custom' })
  try {
    const { default: Header } = await server.ssrLoadModule('/src/components/Header/Header.tsx')
    const render = (isAuthenticated, user) => {
      const store = configureStore({ reducer: { authReducer: () => ({ isAuthenticated, user }) } })
      return renderToString(
        React.createElement(Provider, { store },
          React.createElement(MemoryRouter, null, React.createElement(Header)),
        ),
      )
    }

    assert.match(render(false, null), /href="\/login"/)
    assert.match(render(true, { full_name: 'Ada Lovelace' }), />AL</)
    assert.match(render(true, { full_name: 'Ada' }), />A</)
    assert.match(render(true, null), /Account menu/)
  } finally {
    await server.close()
  }
})

test('CV menu button appears only when CV links are configured', async () => {
  const keys = ['VITE_CV_FULL_STACK_URL', 'VITE_CV_AI_URL', 'VITE_CV_SUPPORT_URL']
  const original = keys.map((key) => process.env[key])
  let server
  try {
    keys.forEach((key) => { delete process.env[key] })
    server = await createServer({ envDir: false, server: { middlewareMode: true, ws: false }, appType: 'custom' })
    const { default: EmptyHero } = await server.ssrLoadModule('/src/components/Hero/Hero.tsx')
    assert.doesNotMatch(renderToString(React.createElement(EmptyHero)), />CVs</)
    await server.close()

    keys.forEach((key, index) => { process.env[key] = `https://example.invalid/cv-${index}.pdf` })
    server = await createServer({ envDir: false, server: { middlewareMode: true, ws: false }, appType: 'custom' })
    const { default: Hero } = await server.ssrLoadModule('/src/components/Hero/Hero.tsx')
    const { site } = await server.ssrLoadModule('/src/site.ts')
    const html = renderToString(React.createElement(Hero))
    assert.match(html, />CVs</)
    assert.match(html, /aria-haspopup="menu"/)
    assert.deepEqual(site.cvs.map(({ label, url }) => [label, url]), [
      ['Full-Stack Developer', 'https://example.invalid/cv-0.pdf'],
      ['AI Engineer', 'https://example.invalid/cv-1.pdf'],
      ['Technical Support Engineer', 'https://example.invalid/cv-2.pdf'],
    ])
  } finally {
    if (server) await server.close()
    keys.forEach((key, index) => {
      if (original[index] === undefined) delete process.env[key]
      else process.env[key] = original[index]
    })
  }
})
