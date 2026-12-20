import type { GridColDef } from '@mui/x-data-grid'
import AdminTable from '../../../components/AdminTable/AdminTable'
import { useAdminTableData } from '../../../components/AdminTable/useAdminTableData'
import type { User } from '../../auth/state/authSlice'
import { useDeleteUser, useGetUsers } from '../state/usersHooks'
import './UserManagementScreen.module.css'

const columns: GridColDef<User>[] = [
  { field: 'id', headerName: 'ID', width: 90 },
  { field: 'full_name', headerName: 'Full name', flex: 1, minWidth: 160 },
  { field: 'email', headerName: 'Email', flex: 1, minWidth: 200 },
  { field: 'company', headerName: 'Company', flex: 1, minWidth: 150 },
  { field: 'job_title', headerName: 'Job title', flex: 1, minWidth: 150 },
  { field: 'role', headerName: 'Role', width: 120 },
]

const UserManagementScreen = () => {
  const table = useAdminTableData(useGetUsers(), useDeleteUser())
  return (
    <div>
      <h2>User Management</h2>
      <AdminTable
        columns={columns}
        searchLabel="Full name"
        deleteWarning="This permanently deletes each user's conversations, messages, related unknown questions, and recruiter contacts."
        {...table}
      />
    </div>
  )
}

export default UserManagementScreen