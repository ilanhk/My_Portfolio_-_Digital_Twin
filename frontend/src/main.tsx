import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import {
  createBrowserRouter,
  createRoutesFromElements,
  redirect,
  Route,
  RouterProvider,
} from 'react-router-dom';
import { Provider } from 'react-redux'
import { store } from './app/store'
import './index.css'
import App from './App.tsx'
import '@fontsource-variable/manrope'
import { ThemeProvider } from '@mui/material/styles'
import { theme } from './theme'

import AdminRoute from './components/Routes/AdminRoute'
import AdminLayout from './components/AdminLayout/AdminLayout'
import PrivateRoute from './components/Routes/PrivateRoute'

import HomeScreen from './pages/HomeScreen/HomeScreen.tsx'
import LoginScreen from './features/auth/Login/LoginScreen'
import RegisterScreen from './features/auth/Register/RegisterScreen'
import EmailVerifiedScreen from './features/auth/EmailVerified/EmailVerified' 
import ResetPasswordScreen from './features/auth/ResetPassword/ResetPasswordScreen'
import ForgotPasswordScreen from './features/auth/ForgotPassword/ForgotPasswordScreen'
import ProfileScreen from './features/users/ProfileScreen/ProfileScreen'
import EditProfileScreen from './features/users/EditProfileScreen/EditProfileScreen'
import AdminScreen from './pages/AdminScreen/AdminScreen.tsx'
import UserManagementScreen from './features/users/UserManagementScreen/UserManagementScreen'
import VisitorManagementScreen from './features/visitors/VisitorManagementScreen/VisitorManagementScreen'
import UnknownQuestionsScreen from './features/unknownQuestions/UnknownQuestionsScreen/UnknownQuestionsScreen'
import ChatViewerScreen from './features/chat/ChatViewerScreen/ChatViewerScreen'
import ProjectManagementScreen from './features/projects/ProjectManagementScreen/ProjectManagementScreen'
import EditProjectScreen from './features/projects/EditProjectScreen/EditProjectScreen'
import AddProjectScreen from './features/projects/AddProjectScreen/AddProjectScreen'
import AddProjectImagesScreen from './features/projects/AddProjectImagesScreen/AddProjectImagesScreen'
import PrivacyScreen from './components/PrivacyScreen/PrivacyScreen'


const router = createBrowserRouter(
  createRoutesFromElements(
    <Route path="/" element={<App />}>
      <Route index={true} path="/" element={<HomeScreen />} />
      <Route path="/login" element={<LoginScreen />} />
      <Route path="/register" element={<RegisterScreen />} />
      <Route path="/forgot-password" element={<ForgotPasswordScreen />} />
      <Route path="/reset-password" element={<ResetPasswordScreen />} />
      <Route path="/email-verified" element={<EmailVerifiedScreen />} />
      <Route path="/chat" loader={() => redirect('/#chat')} />
      <Route path="/chat/:conversationId" loader={({ params }) => redirect(`/?conversation=${encodeURIComponent(params.conversationId ?? '')}#chat`)} />
      <Route path="/privacy" element={<PrivacyScreen />} />
      

      <Route path="" element={<PrivateRoute />}>
        <Route path="/profile" element={<ProfileScreen />} />
        <Route path="/edit-profile" element={<EditProfileScreen />} />
      </Route>

      <Route element={<AdminRoute />}>
        <Route path="/admin" element={<AdminLayout />}>
          <Route index element={<AdminScreen />} />
          <Route path="user-management" element={<UserManagementScreen />} />
          <Route path="visitor-management" element={<VisitorManagementScreen />} />
          <Route path="chat-viewer" element={<ChatViewerScreen />} />
          <Route path="unknown-questions" element={<UnknownQuestionsScreen />} />
          <Route path="project-management" element={<ProjectManagementScreen />} />
          <Route path="edit-project/:projectId" element={<EditProjectScreen />} />
          <Route path="add-project" element={<AddProjectScreen />} />
          <Route path="add-project-images" element={<AddProjectImagesScreen />} />

        </Route>
      </Route>

    </Route>
  )
);

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Provider store={store}>
      <ThemeProvider theme={theme}>
        <RouterProvider router={router} />
      </ThemeProvider>
    </Provider>
  </StrictMode>,
)
