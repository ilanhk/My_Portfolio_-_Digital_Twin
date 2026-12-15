import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { configureStore } from '@reduxjs/toolkit'
import { createServer } from 'vite'

let server
let store
let auth
let chat
let projects
let users
let visitors
const calls = []
let pendingVisitors
let pendingProjects
let delayProjects = false

before(async () => {
  server = await createServer({ envDir: false, server: { middlewareMode: true, ws: false }, appType: 'custom' })
  ;({ store } = await server.ssrLoadModule('/src/app/store.ts'))
  auth = await server.ssrLoadModule('/src/features/auth/state/authSlice.ts')
  chat = await server.ssrLoadModule('/src/features/chat/state/chatSlice.ts')
  projects = await server.ssrLoadModule('/src/features/projects/state/projectsSlice.ts')
  users = await server.ssrLoadModule('/src/features/users/state/usersSlice.ts')
  visitors = await server.ssrLoadModule('/src/features/visitors/state/visitorsSlice.ts')
})

after(async () => {
  await server?.close()
})

test('chat displays the user message while waiting and appends the reply once', async () => {
  const originalFetch = globalThis.fetch
  const chatStore = configureStore({
    reducer: { authReducer: auth.default, chatReducer: chat.default },
  })
  let resolveReply
  let requestStarted
  const started = new Promise((resolve) => { requestStarted = resolve })
  globalThis.fetch = async (url) => {
    if (url === '/csrf-token') return Response.json({ csrf_token: 'token' })
    if (url === '/chat') {
      requestStarted()
      return new Promise((resolve) => { resolveReply = resolve })
    }
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    const pending = chatStore.dispatch(chat.sendMessage({ message: '  Hello  ' }))
    assert.deepEqual(chatStore.getState().chatReducer.messages, [{ role: 'user', content: 'Hello' }])
    assert.equal(chatStore.getState().chatReducer.status, 'loading')
    await started
    const duplicate = await chatStore.dispatch(chat.sendMessage({ message: 'Another' }))
    assert.equal(duplicate.meta.condition, true)
    assert.equal(chatStore.getState().chatReducer.messages.length, 1)

    resolveReply(Response.json({ reply: 'Hi', conversation_id: 7 }))
    await pending.unwrap()
    assert.deepEqual(chatStore.getState().chatReducer.messages, [
      { role: 'user', content: 'Hello' },
      { role: 'assistant', content: 'Hi' },
    ])
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('feature requests use the backend contracts and clear private state on logout', async () => {
  const originalFetch = globalThis.fetch
  const user = { id: 1, email: 'test@example.invalid', full_name: 'Test', company: null, job_title: null, hiring_for: null, notes: null, role: null }
  globalThis.fetch = async (url, options) => {
    calls.push({ url, options })
    if (url === '/csrf-token') return Response.json({ csrf_token: 'token' })
    if (url === '/chat') {
      if (JSON.parse(options.body).message === 'fail') return Response.json({ detail: 'Unavailable' }, { status: 503 })
      return Response.json({ reply: 'Hello', conversation_id: 7 })
    }
    if (url === '/auth/verify-2fa' || url === '/auth/logout') return Response.json({ message: 'ok' })
    if (url === '/users/me') return Response.json(user)
    if (url === '/users/') return Response.json([user])
    if (url === '/users/1' && options.method === 'PUT') return Response.json({ ...user, company: 'New' })
    if (url === '/projects/') {
      if (delayProjects) return new Promise((resolve) => { pendingProjects = resolve })
      return Response.json([{ id: 2, title: 'Project', summary: null, github_url: null, deployed_url: null, created_at: 'date', updated_at: 'date', images: [] }])
    }
    if (url === '/projects/2' && options.method === 'PATCH') return Response.json({ message: 'Updated' })
    if (url === '/visitors/?limit=10&offset=0') return Response.json([{ id: 3, full_name: 'Visitor', email: 'visitor@example.invalid' }])
    if (url === '/visitors/3' && options.method === 'DELETE') return new Response(null, { status: 204 })
    if (url === '/visitors/') return new Promise((resolve) => { pendingVisitors = resolve })
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    await store.dispatch(chat.sendMessage({ message: 'Hi' })).unwrap()
    await store.dispatch(chat.sendMessage({ message: 'Again' })).unwrap()
    let chatCalls = calls.filter((call) => call.url === '/chat')
    assert.equal(JSON.parse(chatCalls[1].options.body).conversation_id, undefined)
    assert.equal(chatCalls[0].options.credentials, 'include')
    assert.equal(chatCalls[0].options.headers['X-CSRF-Token'], 'token')
    await assert.rejects(store.dispatch(chat.sendMessage({ message: 'fail' })).unwrap(), { message: 'Unavailable' })
    assert.equal(store.getState().chatReducer.messages.length, 5)
    assert.deepEqual(store.getState().chatReducer.messages.at(-1), {
      role: 'user', content: 'fail', replyFailed: true,
    })
    assert.equal(store.getState().chatReducer.error, 'Unavailable')

    store.dispatch(auth.setCurrentUser({ ...user, role: 'owner' }))
    await store.dispatch(auth.verify2FA({ challenge: 'challenge', code: '123456' })).unwrap()
    assert.equal(store.getState().authReducer.user, null)
    assert.deepEqual(store.getState().chatReducer.messages, [])
    await store.dispatch(auth.getCurrentUser()).unwrap()
    await store.dispatch(chat.sendMessage({ message: 'First' })).unwrap()
    await store.dispatch(chat.sendMessage({ message: 'Second', consent_to_save: true })).unwrap()
    chatCalls = calls.filter((call) => call.url === '/chat')
    assert.equal(JSON.parse(chatCalls.at(-1).options.body).conversation_id, 7)
    assert.equal(JSON.parse(chatCalls.at(-1).options.body).consent_to_save, true)

    await store.dispatch(users.getUsers()).unwrap()
    await store.dispatch(users.updateUser({ id: 1, body: { company: 'New' } })).unwrap()
    assert.equal(store.getState().authReducer.user.company, 'New')
    await store.dispatch(projects.getProjects()).unwrap()
    delayProjects = true
    const pendingList = store.dispatch(projects.getProjects())
    await store.dispatch(projects.updateProject({ id: 2, body: { title: 'Changed', summary: null, github_url: null, deployed_url: null } })).unwrap()
    pendingProjects(Response.json([]))
    await pendingList
    assert.equal(store.getState().projectsReducer.needsRefresh, true)
    assert.equal(store.getState().projectsReducer.items.length, 1)
    await store.dispatch(visitors.getVisitors({ limit: 10, offset: 0 })).unwrap()
    await store.dispatch(visitors.deleteVisitor(3)).unwrap()
    assert.deepEqual(store.getState().visitorsReducer.items, [])

    const pending = store.dispatch(visitors.getVisitors())
    await store.dispatch(auth.logout()).unwrap()
    pendingVisitors(Response.json([{ id: 4, full_name: 'Late', email: 'late@example.invalid' }]))
    await pending
    assert.deepEqual(store.getState().visitorsReducer.items, [])
    assert.deepEqual(store.getState().usersReducer.items, [])
    assert.deepEqual(store.getState().chatReducer.messages, [])
  } finally {
    globalThis.fetch = originalFetch
  }
})
