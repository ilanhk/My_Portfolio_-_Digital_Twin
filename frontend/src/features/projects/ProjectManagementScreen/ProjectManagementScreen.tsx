import type { GridColDef } from '@mui/x-data-grid'
import { Button } from '@mui/material'
import { Link, useNavigate } from 'react-router-dom'
import AdminTable from '../../../components/AdminTable/AdminTable'
import { useAdminTableData } from '../../../components/AdminTable/useAdminTableData'
import type { Project } from '../state/projectsSlice'
import { useDeleteProject, useGetProjects } from '../state/projectsHooks'
import styles from './ProjectManagementScreen.module.css'


const columns: GridColDef<Project>[] = [
  { field: 'id', headerName: 'ID', width: 90 },
  { field: 'title', headerName: 'Title', width: 90 },
  { field: 'summary', headerName: 'Description', width: 150 },
  { field: 'github_url', headerName: 'GitHub URL', width: 200 },
  { field: 'deployed_url', headerName: 'Live URL', width: 200 },
  {field: 'tech_stack', headerName: 'Tech Stack', width: 300,
  valueGetter: (_value, row) =>
    Object.entries(row.tech_stack ?? {})
      .map(([category, items]) => `${category}: ${items.join(', ')}`)
      .join(' | '),},
  { field: 'sort_order', headerName: 'Sort Order', width: 90 },
  { field: 'created_at', headerName: 'Created', width: 200 },
  { field: 'updated_at', headerName: 'Updated', width: 200 },

 
]

export default function ProjectManagementScreen() {
  const navigate = useNavigate()
  const table = useAdminTableData(useGetProjects(), useDeleteProject())
  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h2>Project Management</h2>
      </div>
      <Button component={Link} to="/admin/add-project" variant="contained" color="primary">
        Add Project
      </Button>
      <AdminTable columns={columns} searchLabel="Project" onRowClick={(row) => navigate(`/admin/edit-project/${row.id}`)} {...table} />
    </div>
  )
}





