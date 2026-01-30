package com.example.interviewagent.ui.screen

import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.navigation.NavController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.example.interviewagent.ui.component.BottomNavigationBar

@Composable
fun MainScreen(navController: NavController) {
    val mainNavController = rememberNavController()
    val currentRoute = mainNavController.currentBackStackEntryAsState().value?.destination?.route

    Scaffold(
        bottomBar = {
            BottomNavigationBar(
                currentRoute = currentRoute ?: "home",
                onNavigate = { route ->
                    if (currentRoute != route) {
                        mainNavController.navigate(route) {
                            popUpTo(mainNavController.graph.startDestinationId) {
                                saveState = true
                            }
                            launchSingleTop = true
                            restoreState = true
                        }
                    }
                }
            )
        }
    ) { innerPadding ->
        MainNavHost(
            mainNavController = mainNavController,
            parentNavController = navController,
            modifier = Modifier.padding(innerPadding)
        )
    }
}

@Composable
fun MainNavHost(
    mainNavController: androidx.navigation.NavHostController,
    parentNavController: NavController,
    modifier: Modifier = Modifier
) {
    NavHost(
        navController = mainNavController,
        startDestination = "home",
        modifier = modifier
    ) {
        composable("home") {
            HomeScreen(navController = parentNavController)
        }
        composable("study") {
            StudyScreen()
        }
        composable("profile") {
            ProfileScreen(navController = parentNavController)
        }
    }
}