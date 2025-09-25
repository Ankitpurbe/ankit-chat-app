import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import ChatScreen from './ChatScreen';
import ConversationsScreen from './ConversationsScreen';
import { StatusBar } from 'expo-status-bar';

const Stack = createStackNavigator();

export default function App() {
  return (
    <SafeAreaProvider>
      <NavigationContainer>
        <StatusBar style="light" backgroundColor="#1a1a1a" />
        <Stack.Navigator 
          initialRouteName="Conversations"
          screenOptions={{
            headerStyle: {
              backgroundColor: '#1a1a1a',
            },
            headerTintColor: '#ffffff',
            headerTitleStyle: {
              fontWeight: 'bold',
            },
          }}
        >
          <Stack.Screen 
            name="Conversations" 
            component={ConversationsScreen} 
            options={{ 
              title: 'Ankit Chat Bot',
              headerStyle: {
                backgroundColor: '#1a1a1a',
              },
              headerTintColor: '#ffffff',
            }} 
          />
          <Stack.Screen 
            name="Chat" 
            component={ChatScreen} 
            options={({ route }) => ({ 
              title: route.params?.title || 'Chat',
              headerStyle: {
                backgroundColor: '#1a1a1a',
              },
              headerTintColor: '#ffffff',
            })} 
          />
        </Stack.Navigator>
      </NavigationContainer>
    </SafeAreaProvider>
  );
}