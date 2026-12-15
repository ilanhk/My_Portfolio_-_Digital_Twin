import assert from 'node:assert/strict'
import { test } from 'node:test'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'

test('project gallery handles multiple, single, and missing images', async () => {
  const server = await createServer({ envDir: false, server: { middlewareMode: true, ws: false }, appType: 'custom' })
  try {
    const { default: Project } = await server.ssrLoadModule('/src/features/projects/Project/Project.tsx')
    const props = { id: 1, title: 'Example', summary: null, github_url: null }
    const images = [
      { id: 1, image_url: '/first.png', alt_text: 'First', sort_order: 0 },
      { id: 2, image_url: '/second.png', alt_text: null, sort_order: 1 },
    ]
    const gallery = renderToStaticMarkup(React.createElement(Project, { ...props, images }))
    assert.match(gallery, /alt="First"/)
    assert.match(gallery, /aria-label="Previous image"/)
    assert.match(gallery, /aria-label="Next image"/)
    assert.match(gallery, /aria-label="Show image 2 of 2"/)

    const single = renderToStaticMarkup(React.createElement(Project, { ...props, images: [images[1]] }))
    assert.match(single, /alt="Example screenshot 1"/)
    assert.doesNotMatch(single, /aria-label="Next image"/)
    assert.doesNotMatch(single, /aria-label="Show image/)

    const empty = renderToStaticMarkup(React.createElement(Project, props))
    assert.doesNotMatch(empty, /aria-roledescription="carousel"/)
  } finally {
    await server.close()
  }
})
