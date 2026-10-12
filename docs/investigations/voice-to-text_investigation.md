# Investigation for Voice-to-Text Implementation

This document contains an investigation of  Voice-to-Text in the Senior Forum project and how we can implement it.

## High Level Summary
In order to implement Voice-to-Text in our project we need the following:
1. A Voice-To-Text Icon (or box) should appear where we wish to implement it
    * Examples include Post Creation, Post Replying, and Search
2. The Voice-to-Text Icon can be enabled and disabled by the user. It should also ask for permission to use a device's microphone *before* recording
3. A user can speak and their words are properly recorded by Misago
4. The words appear while the user speaks or after they disable the feature.

## What methods are available?
Misago has no built-in Voice-to-Text feature, but we can implement it using APIs:
* Browser *SpeechRecognition* API
    * This is already built into most browsers. It supports real-time speech input, language selection, and various events to handle speech detection and results.
    * See [this link](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition) for more information about the API
    * To implement it, we'd need to find out which part of Misago controls the input boxes and add a speech-to-text button. Then, we connect that feature to the *SpeechRecognition* API. 
* Google AI-Based Text-to-Speech
    * Though it's more complicated, Google Cloud might give us more control since it's AI powered
    * Setup would be the same, except the recorded speech would go to Google for conversion instead of the browser itself.
    * Using this would also add another service to the structure of our project unless we use Google Cloud for some other feature.

## Summary
I think using the Browser API is the way to go. It's simple enough to implement without distracting from other commitments, and it is reliable since it works within a user's browser. For implementation, the *SpeechRecognition* API will be added using JavaScript, and the Misago frontend can be edited to process that data like keyboard input. Then, a CSS file can change the design of the icon/button to fit accessibility needs.

## Highlighted Sources
* [Browser API Tutorial](https://dev.to/devsmitra/speech-to-text-application-in-few-lines-of-javascript-and-html-3d3n)
    * Note, this is for HTML, and I believe Misago uses something else in the frontend folder for managing how text is entered
    * [Browser Tutorial Github](https://github.com/devsmitra/text-to-speech)
* [Google Cloud Speech-To-Text](https://cloud.google.com/text-to-speech)