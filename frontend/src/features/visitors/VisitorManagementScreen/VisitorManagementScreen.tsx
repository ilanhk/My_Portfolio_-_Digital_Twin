import type { GridColDef } from '@mui/x-data-grid'
import AdminTable from '../../../components/AdminTable/AdminTable'
import { useAdminTableData } from '../../../components/AdminTable/useAdminTableData'
import { useDeleteVisitor, useGetVisitors } from '../state/visitorsHooks'
import type { Visitor } from '../state/visitorsSlice'
import './VisitorManagementScreen.module.css'

const columns: GridColDef<Visitor>[] = [
  { field: 'id', headerName: 'ID', width: 90 },
  { field: 'full_name', headerName: 'Full name', flex: 1, minWidth: 160 },
  { field: 'email', headerName: 'Email', flex: 1, minWidth: 200 },
  { field: 'company', headerName: 'Company', flex: 1, minWidth: 150 },
  { field: 'job_title', headerName: 'Job title', flex: 1, minWidth: 150 },
  { field: 'created_at', headerName: 'Created', width: 200 },
]

const VisitorManagementScreen = () => {
  const table = useAdminTableData(useGetVisitors(), useDeleteVisitor())
  return (
    <div>
      <h2>Visitor Management</h2>
      <AdminTable columns={columns} searchLabel="Full name" {...table} />
    </div>
  )
}

export default VisitorManagementScreen