import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Stack, TextField } from '@mui/material'
import type { GridColDef, GridPaginationModel } from '@mui/x-data-grid'
import AdminTable from '../../../components/AdminTable/AdminTable'
import { request } from '../../../app/api'
import styles from './ChatViewerScreen.module.css'

type Conversation = {
  id: number
  title: string
  user_id: number | null
  visitor_id: number | null
  full_name: string | null
  company: string | null
  created_at: string
  updated_at: string
}

type Message = { id: number; role: 'user' | 'assistant'; content: string }
type Filters = { conversationId?: number; userId?: number; visitorId?: number; category: string }

const columns: GridColDef<Conversation>[] = [
  { field: 'id', headerName: 'Conversation ID', width: 140 },
  { field: 'title', headerName: 'Title', flex: 1, minWidth: 200 },
  { field: 'user_id', headerName: 'User ID', width: 100 },
  { field: 'visitor_id', headerName: 'Visitor ID', width: 100 },
  { field: 'full_name', headerName: 'Full name', flex: 1, minWidth: 150 },
  { field: 'company', headerName: 'Company', flex: 1, minWidth: 150 },
  { field: 'created_at', headerName: 'Created', width: 180 },
  { field: 'updated_at', headerName: 'Updated', width: 180 },
]

function parseId(value: string): number | undefined {
  if (!value.trim()) return undefined
  const parsed = Number(value.trim())
  if (!/^\d+$/.test(value.trim()) || !Number.isSafeInteger(parsed) || parsed < 1) {
    throw new Error('IDs must be positive whole numbers.')
  }
  return parsed
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Request failed'
}

export default function ChatViewerScreen() {
  const [conversationId, setConversationId] = useState('')
  const [userId, setUserId] = useState('')
  const [visitorId, setVisitorId] = useState('')
  const [category, setCategory] = useState('all')
  const [filters, setFilters] = useState<Filters>({ category: 'all' })
  const [searchError, setSearchError] = useState('')
  const [model, setModel] = useState<GridPaginationModel>({ page: 0, pageSize: 10 })
  const [rows, setRows] = useState<Conversation[]>([])
  const [hasNextPage, setHasNextPage] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<Conversation | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [messagesLoading, setMessagesLoading] = useState(false)
  const [messagesError, setMessagesError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const query = new URLSearchParams({
      limit: String(model.pageSize + 1),
      offset: String(model.page * model.pageSize),
    })
    if (filters.conversationId !== undefined) query.set('conversation_id', String(filters.conversationId))
    if (filters.userId !== undefined) query.set('user_id', String(filters.userId))
    if (filters.visitorId !== undefined) query.set('visitor_id', String(filters.visitorId))
    if (filters.category !== 'all') query.set('category', filters.category)
    request<Conversation[]>(`/conversations/?${query}`, { signal: controller.signal }).then((items) => {
      if (controller.signal.aborted) return
      setRows(items.slice(0, model.pageSize))
      setHasNextPage(items.length > model.pageSize)
      setLoading(false)
    }).catch((reason: unknown) => {
      if (controller.signal.aborted) return
      setRows([])
      setHasNextPage(false)
      setError(errorMessage(reason))
      setLoading(false)
    })
    return () => controller.abort()
  }, [filters, model])

  useEffect(() => {
    if (!selected) return
    const controller = new AbortController()
    request<Message[]>(`/messages/owner/${selected.id}`, { signal: controller.signal }).then((items) => {
      if (controller.signal.aborted) return
      setMessages(items)
      setMessagesLoading(false)
    }).catch((reason: unknown) => {
      if (controller.signal.aborted) return
      setMessagesError(errorMessage(reason))
      setMessagesLoading(false)
    })
    return () => controller.abort()
  }, [selected])

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    try {
      setFilters({
        conversationId: parseId(conversationId),
        userId: parseId(userId),
        visitorId: parseId(visitorId),
        category,
      })
      setModel((previous) => ({ ...previous, page: 0 }))
      setSearchError('')
      setLoading(true)
      setError(null)
    } catch (reason) {
      setSearchError(errorMessage(reason))
    }
  }

  function changePage(next: GridPaginationModel) {
    setModel(next)
    setLoading(true)
    setError(null)
  }

  function openConversation(conversation: Conversation) {
    setMessages([])
    setMessagesError(null)
    setMessagesLoading(true)
    setSelected(conversation)
  }

  return (
    <div>
      <h2>Conversations</h2>
      <Box component="form" onSubmit={search} className={styles.search}>
        <TextField label="Conversation ID" value={conversationId} onChange={(event) => setConversationId(event.target.value)} slotProps={{ htmlInput: { inputMode: 'numeric' } }} />
        <TextField label="User ID" value={userId} onChange={(event) => setUserId(event.target.value)} slotProps={{ htmlInput: { inputMode: 'numeric' } }} />
        <TextField label="Visitor ID" value={visitorId} onChange={(event) => setVisitorId(event.target.value)} slotProps={{ htmlInput: { inputMode: 'numeric' } }} />
        <TextField select label="Conversation type" value={category} onChange={(event) => setCategory(event.target.value)}>
          <MenuItem value="all">All conversations</MenuItem>
          <MenuItem value="registered">Registered users</MenuItem>
          <MenuItem value="visitor">Known visitors</MenuItem>
          <MenuItem value="other">Other guests</MenuItem>
        </TextField>
        <Button type="submit" variant="contained">Search</Button>
      </Box>
      {searchError && <Alert severity="error">{searchError}</Alert>}
      <AdminTable
        columns={columns}
        rows={rows}
        loading={loading}
        error={error}
        onRowClick={openConversation}
        pagination={{ model, onChange: changePage, hasNextPage }}
      />
      <Dialog open={selected !== null} onClose={() => setSelected(null)} fullWidth maxWidth="md">
        <DialogTitle>Conversation {selected?.id}: {selected?.title}</DialogTitle>
        <DialogContent>
          {messagesLoading && <p>Loading messages...</p>}
          {messagesError && <Alert severity="error">{messagesError}</Alert>}
          {!messagesLoading && !messagesError && messages.length === 0 && <p>No messages in this conversation.</p>}
          <Stack spacing={2}>
            {messages.map((message) => (
              <div key={message.id} className={styles.message}>
                <strong>{message.role === 'user' ? 'User' : 'Assistant'}</strong>
                <p>{message.content}</p>
              </div>
            ))}
          </Stack>
        </DialogContent>
        <DialogActions><Button onClick={() => setSelected(null)}>Close</Button></DialogActions>
      </Dialog>
    </div>
  )
}
