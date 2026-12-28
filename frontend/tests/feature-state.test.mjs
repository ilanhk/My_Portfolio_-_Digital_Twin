import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { configureStore } from '@reduxjs/toolkit'
import { createServer } from 'vite'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { Provider } from 'react-redux'
import { MemoryRouter } from 'react-router-dom'
import { createTheme, ThemeProvider } from '@mui/material/styles'

let server
let store
let auth
let chat
let conversations
let ConversationsSideBar
let MessagesPerConversationsChart
let UsersCreatedChart
let VisitorsCreatedChart
let HomeScreen
let ChatViewerScreen
let AdminTable
let ResponsiveAdminRows
let collectSelectedCopyValues
let writeSelectedCopyValues
let UnknownQuestionsScreen
let projects
let users
let visitors
let unknownQuestions
let unknownQuestionSelectors
let uploadProjectImages
const calls = []
let pendingVisitors
let pendingProjects
let delayProjects = false

before(async () => {
  server = await createServer({ envDir: false, server: { middlewareMode: true, ws: false }, appType: 'custom' })
  ;({ store } = await server.ssrLoadModule('/src/app/store.ts'))
  auth = await server.ssrLoadModule('/src/features/auth/state/authSlice.ts')
  chat = await server.ssrLoadModule('/src/features/chat/state/chatSlice.ts')
  conversations = await server.ssrLoadModule('/src/features/conversations/state/conversationsSlice.ts')
  ;({ default: ConversationsSideBar } = await server.ssrLoadModule('/src/features/conversations/ConversationsSideBar/ConversationsSideBar.tsx'))
  ;({ MessagesPerConversationsChart } = await server.ssrLoadModule('/src/features/conversations/MessagesPerConversationsChart/MessagesPerConversationsChart.tsx'))
  ;({ UsersCreatedChart } = await server.ssrLoadModule('/src/features/users/UsersCreatedChart/UsersCreatedChart.tsx'))
  ;({ VisitorsCreatedChart } = await server.ssrLoadModule('/src/features/visitors/VisitorsCreatedChart/VisitorsCreatedChart.tsx'))
  ;({ default: HomeScreen } = await server.ssrLoadModule('/src/pages/HomeScreen/HomeScreen.tsx'))
  ;({ default: ChatViewerScreen } = await server.ssrLoadModule('/src/features/chat/ChatViewerScreen/ChatViewerScreen.tsx'))
  ;({ default: AdminTable } = await server.ssrLoadModule('/src/components/AdminTable/AdminTable.tsx'))
  ;({ default: ResponsiveAdminRows } = await server.ssrLoadModule('/src/components/AdminTable/ResponsiveAdminRows.tsx'))
  ;({ collectSelectedCopyValues, writeSelectedCopyValues } = await server.ssrLoadModule('/src/components/AdminTable/copySelection.ts'))
  ;({ default: UnknownQuestionsScreen } = await server.ssrLoadModule('/src/features/unknownQuestions/UnknownQuestionsScreen/UnknownQuestionsScreen.tsx'))
  projects = await server.ssrLoadModule('/src/features/projects/state/projectsSlice.ts')
  users = await server.ssrLoadModule('/src/features/users/state/usersSlice.ts')
  visitors = await server.ssrLoadModule('/src/features/visitors/state/visitorsSlice.ts')
  unknownQuestions = await server.ssrLoadModule('/src/features/unknownQuestions/state/unknownQuestionsSlice.ts')
  unknownQuestionSelectors = await server.ssrLoadModule('/src/features/unknownQuestions/state/unknownQuestionsSelectors.ts')
  ;({ uploadProjectImages } = await server.ssrLoadModule('/src/features/projects/state/uploadProjectImages.ts'))
})

test('analytics requests keep chart state independent and ignore stale results', async () => {
  const originalFetch = globalThis.fetch
  const cases = [
    { reducer: users.default, key: 'usersReducer', thunk: users.loadUserStats, path: '/users/analytics' },
    { reducer: visitors.default, key: 'visitorsReducer', thunk: visitors.loadVisitorStats, path: '/visitors/analytics' },
  ]
  try {
    for (const { reducer, key, thunk, path } of cases) {
      const analyticsStore = configureStore({ reducer: { [key]: reducer } })
      let resolveFirst
      globalThis.fetch = async (url, options) => {
        assert.equal(options.credentials, 'include')
        if (url === `${path}?range=day`) return new Promise((resolve) => { resolveFirst = resolve })
        if (url === `${path}?range=month`) return Response.json([{ date: '2026-12-01', count: 4 }])
        if (url === `${path}?range=week`) return Response.json({ detail: 'Not authorized' }, { status: 403 })
        throw new Error(`Unexpected request: ${url}`)
      }

      const first = analyticsStore.dispatch(thunk('day'))
      assert.equal(analyticsStore.getState()[key].statsStatus, 'loading')
      assert.equal(analyticsStore.getState()[key].status, 'idle')
      await analyticsStore.dispatch(thunk('month')).unwrap()
      resolveFirst(Response.json([{ date: '2026-12-28', count: 1 }]))
      await first
      assert.deepEqual(analyticsStore.getState()[key].stats, [{ date: '2026-12-01', count: 4 }])
      assert.equal(analyticsStore.getState()[key].statsStatus, 'succeeded')

      await analyticsStore.dispatch(thunk('week'))
      assert.equal(analyticsStore.getState()[key].statsStatus, 'failed')
      assert.equal(analyticsStore.getState()[key].statsError, 'Not authorized')
      analyticsStore.dispatch(auth.logout.fulfilled(undefined, 'logout'))
      assert.equal(analyticsStore.getState()[key].statsStatus, 'idle')
      assert.equal(analyticsStore.getState()[key].statsError, null)
    }
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('created charts display their own loading, empty and error states', () => {
  const cases = [
    { component: UsersCreatedChart, reducer: users.default, key: 'usersReducer' },
    { component: VisitorsCreatedChart, reducer: visitors.default, key: 'visitorsReducer' },
  ]
  for (const { component, reducer, key } of cases) {
    const render = (status) => {
      const state = { ...reducer(undefined, { type: 'init' }), statsStatus: status }
      const chartStore = configureStore({ reducer: { [key]: reducer }, preloadedState: { [key]: state } })
      return renderToStaticMarkup(createElement(Provider, { store: chartStore }, createElement(component)))
    }

    assert.match(render('loading'), /Loading/)
    const empty = render('succeeded')
    assert.match(empty, /No data yet/)
    assert.match(empty, /aria-pressed="true"[^>]*>Daily/)
    const failed = render('failed')
    assert.match(failed, /role="alert"/)
    assert.match(failed, />Retry<\/button>/)
  }
})

test('chart data has a textual table alternative', () => {
  const chartStore = configureStore({
    reducer: { usersReducer: users.default },
    preloadedState: { usersReducer: {
      ...users.default(undefined, { type: 'init' }),
      statsStatus: 'succeeded',
      stats: [{ date: '2026-12-28', count: 7 }],
    } },
  })
  const html = renderToStaticMarkup(createElement(Provider, { store: chartStore }, createElement(UsersCreatedChart)))
  assert.match(html, /View data as a table/)
  assert.match(html, /2026-12-28/)
  assert.match(html, />7<\/td>/)
})

test('responsive admin rows keep page selection and show all fields', () => {
  let selected = new Set([99])
  const props = {
    columns: [{ field: 'id', headerName: 'ID' }, { field: 'name', headerName: 'Name' }, { field: 'tech', headerName: 'Tech stack' }],
    rows: [{ id: 1, name: 'Example', tech: { Backend: ['Python', 'FastAPI'] } }, { id: 2, name: 'Other', tech: null }],
    selected, selectable: true, busy: false, hasError: false,
    onSelectionChange: (ids) => { selected = ids },
    pagination: { model: { page: 0, pageSize: 10 }, onChange: () => {}, hasNextPage: true },
  }
  const html = renderToStaticMarkup(createElement(ResponsiveAdminRows, props))
  assert.match(html, /Example/)
  assert.match(html, /Backend: Python, FastAPI/)
  assert.match(html, /Page 1/)

  const tree = ResponsiveAdminRows(props)
  const selectAll = tree.props.children[0]
  selectAll.props.control.props.onChange({ target: { checked: true } })
  assert.deepEqual([...selected].sort((a, b) => a - b), [1, 2, 99])
  const updated = ResponsiveAdminRows({ ...props, selected })
  updated.props.children[0].props.control.props.onChange({ target: { checked: false } })
  assert.deepEqual([...selected], [99])

  const failed = renderToStaticMarkup(createElement(ResponsiveAdminRows, { ...props, rows: [], hasError: true }))
  assert.doesNotMatch(failed, /No rows found/)
})

test('wide admin tables use cards only on mobile screens', () => {
  const renderAt = (width) => {
    const theme = createTheme({
      components: {
        MuiUseMediaQuery: {
          defaultProps: { ssrMatchMedia: (query) => ({ matches: width <= Number(query.match(/\d+/)?.[0]) }) },
        },
      },
    })
    return renderToStaticMarkup(createElement(ThemeProvider, { theme },
      createElement(AdminTable, {
        columns: [{ field: 'name', headerName: 'Name', width: 1000 }],
        rows: [{ id: 1, name: 'Example' }],
        onDelete: async () => {},
      })))
  }
  assert.match(renderAt(600), /Select row 1/)
  assert.doesNotMatch(renderAt(601), /Select row 1/)
  assert.doesNotMatch(renderAt(1024), /Select row 1/)
})

test('network failures show a helpful message', async () => {
  const originalFetch = globalThis.fetch
  const testStore = configureStore({ reducer: { usersReducer: users.default } })
  globalThis.fetch = async () => { throw new TypeError('Failed to fetch') }
  try {
    await assert.rejects(testStore.dispatch(users.loadUserStats('day')).unwrap(), { message: 'Unable to connect. Check your connection and try again.' })
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('messages-per-conversation analytics uses its own state and clears on logout', async () => {
  const originalFetch = globalThis.fetch
  const analyticsStore = configureStore({ reducer: { conversationsReducer: conversations.default } })
  let resolveFirst
  globalThis.fetch = async (url, options) => {
    assert.equal(url, '/conversations/analytics/messages-per-conversation')
    assert.equal(options.credentials, 'include')
    return new Promise((resolve) => { resolveFirst = resolve })
  }
  try {
    const pending = analyticsStore.dispatch(conversations.loadMessagesPerConversation())
    assert.equal(analyticsStore.getState().conversationsReducer.messagesPerConversationStatus, 'loading')
    resolveFirst(Response.json([{ conversation_id: '42', count: 8 }]))
    await pending.unwrap()
    assert.deepEqual(analyticsStore.getState().conversationsReducer.messagesPerConversation, [
      { conversation_id: '42', count: 8 },
    ])
    assert.equal(analyticsStore.getState().conversationsReducer.messagesPerConversationStatus, 'succeeded')

    globalThis.fetch = async () => Response.json({ detail: 'Not authorized' }, { status: 403 })
    await analyticsStore.dispatch(conversations.loadMessagesPerConversation())
    assert.equal(analyticsStore.getState().conversationsReducer.messagesPerConversationStatus, 'failed')
    assert.equal(analyticsStore.getState().conversationsReducer.messagesPerConversationError, 'Not authorized')

    globalThis.fetch = async () => new Promise((resolve) => { resolveFirst = resolve })
    const late = analyticsStore.dispatch(conversations.loadMessagesPerConversation())
    analyticsStore.dispatch(auth.logout.fulfilled(undefined, 'logout'))
    resolveFirst(Response.json([{ conversation_id: '99', count: 2 }]))
    await late
    assert.deepEqual(analyticsStore.getState().conversationsReducer.messagesPerConversation, [])
    assert.equal(analyticsStore.getState().conversationsReducer.messagesPerConversationStatus, 'idle')
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('messages-per-conversation chart displays its loading, empty and error states', () => {
  const initialState = conversations.default(undefined, { type: 'init' })
  const render = (state) => {
    const chartStore = configureStore({
      reducer: { conversationsReducer: conversations.default },
      preloadedState: { conversationsReducer: { ...initialState, ...state } },
    })
    return renderToStaticMarkup(createElement(Provider, { store: chartStore }, createElement(MessagesPerConversationsChart)))
  }

  assert.match(render({ messagesPerConversationStatus: 'loading' }), /Loading/)
  const empty = render({ messagesPerConversationStatus: 'succeeded' })
  assert.match(empty, /No data yet/)
  assert.doesNotMatch(empty, /Daily|Weekly|Monthly/)
  assert.match(render({ messagesPerConversationStatus: 'failed', messagesPerConversationError: 'Not authorized' }), /Not authorized/)
})

test('conversation viewer provides ID and type filters without deletion controls', () => {
  const html = renderToStaticMarkup(createElement(ChatViewerScreen))
  assert.match(html, /Conversation ID/)
  assert.match(html, /User ID/)
  assert.match(html, /Visitor ID/)
  assert.match(html, /Conversation type/)
  assert.match(html, /All conversations/)
  assert.doesNotMatch(html, /Delete selected/)
})

test('editable admin tables retain search and deletion controls', () => {
  const html = renderToStaticMarkup(createElement(AdminTable, {
    columns: [], rows: [], searchLabel: 'Full name',
    onSearch: () => {}, onDelete: async () => {}, onDeleted: () => {},
  }))
  assert.match(html, /Full name/)
  assert.match(html, /Delete selected/)
  assert.doesNotMatch(html, /Copy selected/)
})

test('unknown questions offer copy with selected text retained across pages', async () => {
  const questionStore = configureStore({
    reducer: { authReducer: auth.default, unknownQuestionsReducer: unknownQuestions.default },
  })
  const html = renderToStaticMarkup(createElement(Provider, { store: questionStore }, createElement(UnknownQuestionsScreen)))
  assert.match(html, /Copy selected \(0\)/)

  const getText = (row) => row.question
  const firstPage = [{ id: 1, question: 'First question?' }, { id: 2, question: 'Not selected' }]
  const secondPage = [{ id: 3, question: 'Second question?\nMore detail.' }]
  const first = collectSelectedCopyValues(firstPage, new Set([1]), new Map(), getText)
  const both = collectSelectedCopyValues(secondPage, new Set([1, 3]), first, getText)
  assert.deepEqual([...both.values()], ['First question?', 'Second question?\nMore detail.'])
  let copied
  await writeSelectedCopyValues(new Set([1, 3]), both, { writeText: async (text) => { copied = text } })
  assert.equal(copied, 'First question?\n\nSecond question?\nMore detail.')
  await assert.rejects(writeSelectedCopyValues(new Set([1, 99]), both, { writeText: async () => assert.fail('Must not copy incomplete selection') }), /reselect/)
  await assert.rejects(writeSelectedCopyValues(new Set([1]), both, { writeText: async () => { throw new Error('Permission denied') } }), /Permission denied/)
  const deselected = collectSelectedCopyValues(secondPage, new Set([3]), both, getText)
  assert.deepEqual([...deselected.values()], ['Second question?\nMore detail.'])
})

test('home shows conversation sidebar only to signed-in users', () => {
  const reducers = {
    authReducer: auth.default,
    chatReducer: chat.default,
    conversationsReducer: conversations.default,
    projectsReducer: projects.default,
  }
  function renderHome(isAuthenticated) {
    const homeStore = configureStore({
      reducer: reducers,
      preloadedState: {
        authReducer: { ...auth.default(undefined, { type: 'init' }), isAuthenticated },
      },
    })
    return renderToStaticMarkup(createElement(Provider, { store: homeStore },
      createElement(MemoryRouter, null, createElement(HomeScreen))))
  }

  const signedInHome = renderHome(true)
  const guestHome = renderHome(false)
  assert.match(signedInHome, /aria-label="Conversations"/)
  assert.match(signedInHome, /id="projects"/)
  assert.doesNotMatch(guestHome, /aria-label="Conversations"/)
  assert.match(guestHome, /id="chat"/)
})

test('conversation sidebar renders new chat and highlights the selected conversation', () => {
  const conversationState = {
    ...conversations.default(undefined, { type: 'init' }),
    items: [
      { id: 2, title: 'Earlier chat', title_generated: true, updated_at: '2026-01-01' },
      { id: 3, title: 'Another chat', title_generated: true, updated_at: '2026-01-01' },
    ],
    status: 'succeeded',
  }
  const sidebarStore = configureStore({
    reducer: { authReducer: auth.default, chatReducer: chat.default, conversationsReducer: conversations.default },
    preloadedState: { conversationsReducer: conversationState },
  })
  const html = renderToStaticMarkup(createElement(Provider, { store: sidebarStore },
    createElement(MemoryRouter, { initialEntries: ['/?conversation=2#chat'] }, createElement(ConversationsSideBar))))
  assert.match(html, /New chat/)
  assert.match(html, /href="\/\?conversation=2#chat"/)
  assert.equal((html.match(/aria-current="page"/g) ?? []).length, 1)
  assert.match(html, /Earlier chat/)
})

test('switching conversations and starting a new chat ignore stale messages and replies', async () => {
  const originalFetch = globalThis.fetch
  const authState = { ...auth.default(undefined, { type: 'init' }), isAuthenticated: true }
  const chatStore = configureStore({
    reducer: { authReducer: auth.default, chatReducer: chat.default },
    preloadedState: { authReducer: authState },
  })
  let resolveFirst
  let resolveReply
  let sent
  globalThis.fetch = async (url, options) => {
    if (url === '/csrf-token') return Response.json({ csrf_token: 'token' })
    if (url === '/conversations/mine/1/messages') return new Promise((resolve) => { resolveFirst = resolve })
    if (url === '/conversations/mine/2/messages') return Response.json([{ role: 'user', content: 'second chat' }])
    if (url === '/chat') {
      sent = JSON.parse(options.body)
      return new Promise((resolve) => { resolveReply = resolve })
    }
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    const first = chatStore.dispatch(chat.loadConversationMessages(1))
    await chatStore.dispatch(chat.loadConversationMessages(2)).unwrap()
    resolveFirst(Response.json([{ role: 'user', content: 'old chat' }]))
    await first
    assert.equal(chatStore.getState().chatReducer.conversationId, 2)
    assert.equal(chatStore.getState().chatReducer.messages[0].content, 'second chat')

    const reply = chatStore.dispatch(chat.sendMessage({ message: 'hello' }))
    await new Promise((resolve) => setTimeout(resolve, 0))
    assert.equal(sent.conversation_id, 2)
    chatStore.dispatch(chat.startNewChat())
    resolveReply(Response.json({ reply: 'late reply', conversation_id: 2, is_new: false }))
    await reply
    assert.equal(chatStore.getState().chatReducer.conversationId, null)
    assert.deepEqual(chatStore.getState().chatReducer.messages, [])
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('conversation titles show the first message until generation succeeds and report failures', async () => {
  const originalFetch = globalThis.fetch
  const conversationStore = configureStore({ reducer: { conversationsReducer: conversations.default } })
  let resolveTitle
  globalThis.fetch = async (url) => {
    if (url === '/csrf-token') return Response.json({ csrf_token: 'token' })
    if (url === '/conversations/mine?limit=50&offset=0') return Response.json([{ id: 1, title: 'First message' }])
    if (url === '/conversations/mine/1/title') return new Promise((resolve) => { resolveTitle = resolve })
    if (url === '/conversations/mine/2/title') return Response.json({ detail: 'Could not generate title' }, { status: 502 })
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    await conversationStore.dispatch(conversations.loadConversations(0)).unwrap()
    const title = conversationStore.dispatch(conversations.generateConversationTitle(1))
    await new Promise((resolve) => setTimeout(resolve, 0))
    assert.equal(conversationStore.getState().conversationsReducer.items[0].title, 'First message')
    resolveTitle(Response.json({ title: 'Generated title' }))
    await title.unwrap()
    assert.equal(conversationStore.getState().conversationsReducer.items[0].title, 'Generated title')
    await conversationStore.dispatch(conversations.generateConversationTitle(2))
    assert.equal(conversationStore.getState().conversationsReducer.titleErrors[2], 'Could not generate title')
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('resending a login code sends the challenge and preserves it until cleared', async () => {
  const originalFetch = globalThis.fetch
  const authStore = configureStore({ reducer: { authReducer: auth.default } })
  let resendRequest
  globalThis.fetch = async (url, options) => {
    if (url === '/csrf-token') return Response.json({ csrf_token: 'token' })
    if (url === '/auth/login') return Response.json({ message: 'Code sent', challenge: 'challenge' })
    if (url === '/auth/resend-2fa') {
      resendRequest = options
      return Response.json({ message: 'New code sent' })
    }
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    await authStore.dispatch(auth.login({ email: 'user@example.invalid', password: 'password' })).unwrap()
    assert.deepEqual(await authStore.dispatch(auth.resend2FA('challenge')).unwrap(), { message: 'New code sent' })
    assert.equal(resendRequest.method, 'POST')
    assert.deepEqual(JSON.parse(resendRequest.body), { challenge: 'challenge' })
    assert.equal(authStore.getState().authReducer.challenge, 'challenge')
    authStore.dispatch(auth.clearLoginChallenge())
    assert.equal(authStore.getState().authReducer.challenge, null)
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('multiple project image uploads retain only failed files for retry', async () => {
  const files = [{ name: 'first.png' }, { name: 'second.png' }, { name: 'third.png' }]
  const calls = []
  const upload = (id, file) => ({
    unwrap: async () => {
      calls.push([id, file.name])
      if (file.name === 'second.png') throw new Error('Storage unavailable')
    },
  })
  const result = await uploadProjectImages(7, files, upload)
  assert.deepEqual(calls, [[7, 'first.png'], [7, 'second.png'], [7, 'third.png']])
  assert.deepEqual(result.failed, [files[1]])
  assert.deepEqual(result.errors, ['second.png: Storage unavailable'])
})

test('unknown questions load pages, report errors, and discard stale private data', async () => {
  const originalFetch = globalThis.fetch
  const questionsStore = configureStore({
    reducer: { authReducer: auth.default, unknownQuestionsReducer: unknownQuestions.default },
  })
  const question = { id: 1, conversation_id: 7, question: 'Example?', created_at: '2026-01-01T00:00:00Z' }
  const requested = []
  let resolveSlow
  globalThis.fetch = async (url) => {
    requested.push(url)
    if (url === '/csrf-token') return Response.json({ csrf_token: 'token' })
    if (url === '/auth/logout') return Response.json({ message: 'ok' })
    if (url === '/unknown-questions/?limit=10&offset=0') return Response.json([question])
    if (url === '/unknown-questions/?offset=20') return Response.json({ detail: 'Forbidden' }, { status: 403 })
    if (url === '/unknown-questions/') return new Promise((resolve) => { resolveSlow = resolve })
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    await questionsStore.dispatch(unknownQuestions.getUnknownQuestions({ limit: 10, offset: 0 })).unwrap()
    assert.equal(requested[0], '/unknown-questions/?limit=10&offset=0')
    assert.deepEqual(unknownQuestionSelectors.selectUnknownQuestions(questionsStore.getState()), [question])
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsStatus(questionsStore.getState()), 'succeeded')

    await assert.rejects(questionsStore.dispatch(unknownQuestions.getUnknownQuestions({ offset: 20 })).unwrap(), { message: 'Forbidden' })
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsError(questionsStore.getState()), 'Forbidden')

    const stale = questionsStore.dispatch(unknownQuestions.getUnknownQuestions())
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsStatus(questionsStore.getState()), 'loading')
    await questionsStore.dispatch(unknownQuestions.getUnknownQuestions({ limit: 10, offset: 0 })).unwrap()
    resolveSlow(Response.json([{ ...question, id: 2 }]))
    await stale
    assert.deepEqual(unknownQuestionSelectors.selectUnknownQuestions(questionsStore.getState()), [question])

    const late = questionsStore.dispatch(unknownQuestions.getUnknownQuestions())
    await questionsStore.dispatch(auth.logout()).unwrap()
    resolveSlow(Response.json([question]))
    await late
    assert.deepEqual(unknownQuestionSelectors.selectUnknownQuestions(questionsStore.getState()), [])
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsStatus(questionsStore.getState()), 'idle')
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('deleting unknown questions handles failures and stale list responses', async () => {
  const originalFetch = globalThis.fetch
  const questionsStore = configureStore({
    reducer: { authReducer: auth.default, unknownQuestionsReducer: unknownQuestions.default },
  })
  const question = { id: 1, conversation_id: 7, question: 'Example?', created_at: '2026-01-01T00:00:00Z' }
  let resolveSlowList
  let deleteCall
  globalThis.fetch = async (url, options) => {
    if (url === '/csrf-token') return Response.json({ csrf_token: 'token' })
    if (url === '/unknown-questions/?limit=10') return Response.json([question])
    if (url === '/unknown-questions/') return new Promise((resolve) => { resolveSlowList = resolve })
    if (url === '/unknown-questions/1') {
      deleteCall = options
      return new Response(null, { status: 204 })
    }
    if (url === '/unknown-questions/2') return Response.json({ detail: 'Unknown question not found' }, { status: 404 })
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    await questionsStore.dispatch(unknownQuestions.getUnknownQuestions({ limit: 10 })).unwrap()
    await assert.rejects(questionsStore.dispatch(unknownQuestions.deleteUnknownQuestion(2)).unwrap(), {
      message: 'Unknown question not found',
    })
    assert.deepEqual(unknownQuestionSelectors.selectUnknownQuestions(questionsStore.getState()), [question])
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsStatus(questionsStore.getState()), 'failed')
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsError(questionsStore.getState()), 'Unknown question not found')

    const stale = questionsStore.dispatch(unknownQuestions.getUnknownQuestions())
    await questionsStore.dispatch(unknownQuestions.deleteUnknownQuestion(1)).unwrap()
    assert.equal(deleteCall.method, 'DELETE')
    assert.equal(deleteCall.credentials, 'include')
    assert.equal(deleteCall.headers['X-CSRF-Token'], 'token')
    assert.deepEqual(unknownQuestionSelectors.selectUnknownQuestions(questionsStore.getState()), [])
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsNeedRefresh(questionsStore.getState()), true)

    resolveSlowList(Response.json([question]))
    await stale
    assert.deepEqual(unknownQuestionSelectors.selectUnknownQuestions(questionsStore.getState()), [])
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsStatus(questionsStore.getState()), 'succeeded')
    assert.equal(unknownQuestionSelectors.selectUnknownQuestionsNeedRefresh(questionsStore.getState()), true)
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('users and projects request pages and ignore older list responses', async () => {
  const originalFetch = globalThis.fetch
  const pageStore = configureStore({
    reducer: { authReducer: auth.default, usersReducer: users.default, projectsReducer: projects.default },
  })

  const user = { id: 2, email: 'user@example.invalid', full_name: 'User', company: null, job_title: null, hiring_for: null, notes: null, role: null }
  const project = { id: 2, title: 'Project', summary: null, github_url: null, deployed_url: null, created_at: 'date', updated_at: 'date', images: [] }
  const calls = []
  let resolveUsers
  let resolveProjects
  globalThis.fetch = async (url) => {
    calls.push(url)
    if (url === '/users/') return new Promise((resolve) => { resolveUsers = resolve })
    if (url === '/projects/') return new Promise((resolve) => { resolveProjects = resolve })
    if (url === '/users/?limit=10&offset=0') return Response.json([user])
    if (url === '/projects/?limit=10&offset=20') return Response.json([project])
    throw new Error(`Unexpected request: ${url}`)
  }
  try {
    const oldUsers = pageStore.dispatch(users.getUsers())
    const oldProjects = pageStore.dispatch(projects.getProjects())
    await pageStore.dispatch(users.getUsers({ limit: 10, offset: 0 })).unwrap()
    await pageStore.dispatch(projects.getProjects({ limit: 10, offset: 20 })).unwrap()
    resolveUsers(Response.json([{ ...user, id: 1 }]))
    resolveProjects(Response.json([{ ...project, id: 1 }]))
    await Promise.all([oldUsers, oldProjects])
    assert.ok(calls.includes('/users/?limit=10&offset=0'))
    assert.ok(calls.includes('/projects/?limit=10&offset=20'))
    assert.deepEqual(pageStore.getState().usersReducer.items, [user])
    assert.deepEqual(pageStore.getState().projectsReducer.items, [project])
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('admin lists send search and exact ID filters with pagination', async () => {
  const originalFetch = globalThis.fetch
  const adminStore = configureStore({
    reducer: {
      authReducer: auth.default,
      usersReducer: users.default,
      visitorsReducer: visitors.default,
      unknownQuestionsReducer: unknownQuestions.default,
    },
  })
  const requested = []
  globalThis.fetch = async (url) => {
    requested.push(url)
    return Response.json([])
  }
  try {
    const page = { limit: 11, offset: 10, search: '100% name', id: 2 }
    await adminStore.dispatch(users.getUsers(page)).unwrap()
    await adminStore.dispatch(visitors.getVisitors(page)).unwrap()
    await adminStore.dispatch(unknownQuestions.getUnknownQuestions(page)).unwrap()
    assert.deepEqual(requested, [
      '/users/?limit=11&offset=10&search=100%25+name&id=2',
      '/visitors/?limit=11&offset=10&search=100%25+name&id=2',
      '/unknown-questions/?limit=11&offset=10&search=100%25+name&id=2',
    ])
  } finally {
    globalThis.fetch = originalFetch
  }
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
    if (url === '/users/1' && options.method === 'PUT') return Response.json({ ...user, ...JSON.parse(options.body) })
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
    await store.dispatch(users.updateUser({ id: 1, body: { full_name: 'Updated Name', company: 'New' } })).unwrap()
    assert.deepEqual(JSON.parse(calls.findLast((call) => call.url === '/users/1').options.body), {
      full_name: 'Updated Name', company: 'New',
    })
    assert.equal(store.getState().authReducer.user.full_name, 'Updated Name')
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
