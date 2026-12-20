import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import { addProjectImage, createProject, deleteProject, getProject, getProjects, removeProjectImage, updateProject, uploadProjectImage } from './projectsSlice'
import type { ProjectCreate, ProjectPage, ProjectUpdate } from './projectsSlice'
import { selectProject, selectProjects, selectProjectsError, selectProjectsNeedRefresh, selectProjectsStatus } from './projectsSelectors'

export const useSelectProjects = () => useSelector(selectProjects)
export const useSelectProject = () => useSelector(selectProject)
export const useSelectProjectsStatus = () => useSelector(selectProjectsStatus)
export const useSelectProjectsError = () => useSelector(selectProjectsError)
export const useSelectProjectsNeedRefresh = () => useSelector(selectProjectsNeedRefresh)

export const useGetProjects = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((page: ProjectPage = {}) => dispatch(getProjects(page)), [dispatch])
}
export const useGetProject = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(getProject(id)), [dispatch])
}
export const useCreateProject = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((body: ProjectCreate) => dispatch(createProject(body)), [dispatch])
}
export const useUpdateProject = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number, body: ProjectUpdate) => dispatch(updateProject({ id, body })), [dispatch])
}
export const useDeleteProject = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(deleteProject(id)), [dispatch])
}
export const useAddProjectImage = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((projectId: number, imageUrl: string, altText?: string) =>
    dispatch(addProjectImage({ projectId, imageUrl, altText })), [dispatch])
}
export const useUploadProjectImage = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((projectId: number, file: File) =>
    dispatch(uploadProjectImage({ projectId, file })), [dispatch])
}
export const useRemoveProjectImage = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((projectId: number, imageId: number) =>
    dispatch(removeProjectImage({ projectId, imageId })), [dispatch])
}
