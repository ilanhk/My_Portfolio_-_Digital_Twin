import type { GridColDef } from '@mui/x-data-grid'
import { Box } from '@mui/material'
import AdminTable from '../../../components/AdminTable/AdminTable'
import { useAdminTableData } from '../../../components/AdminTable/useAdminTableData'
import { useDeleteUnknownQuestion, useGetUnknownQuestions } from '../state/unknownQuestionsHooks'
import type { UnknownQuestion } from '../state/unknownQuestionsSlice'
import './UnknownQuestionsScreen.module.css'

const columns: GridColDef<UnknownQuestion>[] = [
  { field: 'id', headerName: 'ID', width: 90 },
  { field: 'conversation_id', headerName: 'Conversation ID', width: 150 },
  {field: 'question', headerName: 'Question', flex: 1, minWidth: 250,
  renderCell: ({ value }) => (
    <Box sx={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word', lineHeight: 1.5, py: 1 }}>
      {value}
    </Box>
  ),},
  { field: 'created_at', headerName: 'Created', width: 200 },
]

export default function UnknownQuestionsScreen() {
  const table = useAdminTableData(useGetUnknownQuestions(), useDeleteUnknownQuestion())
  return (
    <div>
      <h2>Unknown Questions</h2>
      <AdminTable columns={columns} searchLabel="Question" getCopyText={(row) => row.question} autoRowHeight {...table} />
    </div>
  )
}
