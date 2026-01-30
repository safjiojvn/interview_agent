package com.example.interviewagent

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.example.interviewagent.ui.screen.*
import com.example.interviewagent.ui.theme.InterviewAgentTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            InterviewAgentTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = Color.White
                ) {
                    App()
                }
            }
        }
    }
}

@Composable
fun App() {
    val navController = rememberNavController()

    NavHost(
        navController = navController,
        startDestination = "login"
    ) {
        // 认证页面
        composable("login") {
            LoginScreen(navController = navController)
        }
        composable("register") {
            RegisterScreen(navController = navController)
        }

        // 主框架
        composable("main") {
            MainScreen(navController = navController)
        }

        // 子页面
        composable("job_management") {
            JobManagementScreen(navController = navController)
        }
        composable("job_edit/{jobId}") {
            JobEditScreen(navController = navController)
        }

        // 面试流程
        composable("voice_interview") {
            VoiceInterviewScreen(navController = navController)
        }
        composable("video_interview") {
            VideoInterviewScreen(navController = navController)
        }
        composable("algorithm_upload") {
            AlgorithmUploadScreen(navController = navController)
        }
        composable("feedback/{sessionId}") {
            FeedbackScreen(navController = navController)
        }
    }
}