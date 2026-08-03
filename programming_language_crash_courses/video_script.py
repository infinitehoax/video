# video_script.py
# Comprehensive educational video script containing 16 detailed scenes covering Python for newbies and beginners.
# This script is structured to be educational, detailed, and visually engaging.

SCENES = [
    {
        "id": "s1",
        "title": "Welcome to Python",
        "section": "Introduction",
        "voiceover": "Welcome to the ultimate beginner's crash course on Python! Programming is one of the most powerful skills in the modern world, giving you the power to automate boring tasks, analyze complex data, build intelligent AI models, and design beautiful web applications from scratch. But what exactly is a programming language? At its core, programming is simply the art of writing a series of step-by-step instructions that a computer can understand and execute. Today, you will learn Python, the world's most popular and beginner-friendly programming language. Together, we will master Variables, Data Types, Conditionals, Loops, Functions, and Object-Oriented Programming. Don't worry if you have never written a single line of code before; we will go step-by-step, explaining the core mechanical logic behind every single concept. Let us begin our grand journey into the heart of computer science!",
        "visuals": {
            "type": "title_intro",
            "highlights": ["Python", "Beginner's Crash Course", "Master Programming"]
        }
    },
    {
        "id": "s2",
        "title": "Why Choose Python?",
        "section": "Introduction",
        "voiceover": "Created by Guido van Rossum in 1991, Python was intentionally designed to be highly readable, elegant, and extremely simple to write. Unlike other traditional languages that require complex symbols and repetitive boilerplate code, Python's clean syntax reads almost exactly like plain English. This elegant design allows you to spend your precious time solving problems rather than fighting with the spelling and structural rules of the language. Today, Python is the absolute gold standard in Artificial Intelligence, Machine Learning, Data Analytics, Web Development, and Scientific Research. Companies like Google, Netflix, NASA, and Spotify rely heavily on Python to power their core recommendation engines and backend services. By choosing Python, you are opening up an infinite world of creative and professional opportunities.",
        "visuals": {
            "type": "content_intro",
            "highlights": ["Highly readable", "Clean English-like syntax", "Gold standard in AI", "Used by NASA and Google"]
        }
    },
    {
        "id": "s3",
        "title": "Variables: Storage Boxes",
        "section": "Variables",
        "voiceover": "We begin our programming journey with Variables, the fundamental building blocks of all computer programs. Imagine you are moving into a new house. You wouldn't just throw all of your clothes, books, and kitchen plates into a giant, messy pile on the floor. Instead, you would pack them into distinct cardboard storage boxes, write a clear label on the outside of each box, and stack them neatly on your shelves. In computer programming, a variable is exactly like one of these cardboard storage boxes! It is a reserved space in your computer's temporary memory that holds some data. By giving the box a unique name, or label, we can store a value inside it, retrieve that value later, or change the value whenever our program needs to.",
        "visuals": {
            "type": "metaphor_variable",
            "box_label": "age",
            "box_value": "25",
            "highlights": ["reserved space", "memory", "label", "store a value"]
        }
    },
    {
        "id": "s4",
        "title": "Variables in Action",
        "section": "Variables",
        "voiceover": "Let us see how easily we can create and manipulate variables in actual Python code. Look at this educational code sample: 'age = 25' and 'name = \"Alice\"'. In Python, we create a variable by writing the variable's name, followed by a single equals sign, and then the value we want to store. The single equals sign is called the assignment operator. It tells Python to take the value on the right-hand side and stuff it inside the storage box on the left-hand side. In our code, we have created a box labeled 'age' storing the number '25', and a box labeled 'name' storing the text 'Alice'. Later in the script, we can print these variables to the screen or even perform math on them, like adding one to our age.",
        "visuals": {
            "type": "sentence_highlight",
            "sentence": "We assign variables like age = 25 and name = \"Alice\" to store data.",
            "highlights": [
                {"word": "age", "color": "#7c6cff", "label": "Variable Label"},
                {"word": "25", "color": "#98c379", "label": "Integer Value"},
                {"word": "name", "color": "#7c6cff", "label": "Variable Label"},
                {"word": "Alice", "color": "#e06c75", "label": "String Value"}
            ]
        }
    },
    {
        "id": "s5",
        "title": "Variable Quiz",
        "section": "Variables",
        "voiceover": "It is time for your first interactive practice quiz. Look closely at the Python code displayed on your screen. If we run: 'x = 10', then 'y = 5', and finally 'x = y', what will be the final value stored inside the variable 'x'? I am going to give you exactly five seconds to analyze the code. Keep your eyes on the circular progress bar in the center of the screen as it counts down, and try to find the correct value before the timer reaches zero. Good luck, your five seconds begin right now.",
        "visuals": {
            "type": "interactive_quiz",
            "sentence": "x = 10; y = 5; x = y; What is the value of x?",
            "options": ["10", "5", "15"],
            "correct": "5",
            "timer": 5
        }
    },
    {
        "id": "s6",
        "title": "Primitive Data Types",
        "section": "Data Types",
        "voiceover": "Now that we know how variables store information, let us talk about the different kinds of information we can store inside them. These are called Data Types. Just like a real storage box might hold a number, a piece of text, or a simple yes-or-no answer, Python variables can store distinct data types. First, we have Integers, which represent whole numbers with no decimal points, like 'forty-two' or 'negative-seven'. Second, we have Floats, short for floating-point numbers, which represent numbers with decimal precision, like 'three point one four'. Third, we have Strings, which represent plain textual data, and are always enclosed inside matching single or double quotation marks.",
        "visuals": {
            "type": "content_deep",
            "categories": ["Integers (whole numbers: 42)", "Floats (decimal numbers: 3.14)", "Strings (text data: \"Hello\")", "Booleans (True or False)"]
        }
    },
    {
        "id": "s7",
        "title": "Boolean and None Type",
        "section": "Data Types",
        "voiceover": "Beyond numbers and text, Python has two more fundamental primitive data types. First is the Boolean type, which represents simple logical values: 'True' or 'False'. Named after mathematician George Boole, Booleans are the binary decision-makers of programming, representing states like light on or off, logged in or logged out. Second is the 'None' type, which represents the deliberate absence of any value. Think of 'None' as an empty cardboard box. It exists, but there is absolutely nothing inside it yet. It is a highly useful placeholder when you want to create a variable but wait to assign its real content later in the execution of your program.",
        "visuals": {
            "type": "content_intro",
            "highlights": ["Booleans (True / False)", "Binary decision-makers", "None Type (Empty placeholder)", "Deliberate absence of value"]
        }
    },
    {
        "id": "s8",
        "title": "Lists: Organized Storage",
        "section": "Data Types",
        "voiceover": "What happens when we want to store multiple items together under a single label? This is where Python's built-in collection data types shine, beginning with Lists. A list is a ordered, mutable sequence of items wrapped in square brackets and separated by commas. Imagine a multi-slot pill organizer or a chest of drawers. Each drawer has a numerical index, starting from zero. In this list: 'fruits = [\"apple\", \"banana\", \"cherry\"]', 'apple' is at index '0', 'banana' is at index '1', and 'cherry' is at index '2'. Because lists are mutable, we can easily add new items, remove existing ones, or reorder the items at any time during our program's execution.",
        "visuals": {
            "type": "metaphor_list",
            "list_items": ["apple", "banana", "cherry"],
            "highlights": ["ordered sequence", "mutable", "zero-indexed", "square brackets"]
        }
    },
    {
        "id": "s9",
        "title": "Dictionaries: Key-Value Pairs",
        "section": "Data Types",
        "voiceover": "The next incredibly powerful collection type is the Dictionary. Unlike a list where items are found by their numerical position, a dictionary stores data in associated Key-Value pairs, wrapped in curly braces. Think of a physical, real-world language dictionary. You don't look up a word by its page number; instead, you look up a specific 'Key' word to find its 'Value' definition. In Python, dictionaries function exactly the same way. For example, 'user = {\"name\": \"Alice\", \"age\": 25}' stores the value 'Alice' under the key 'name', and the number '25' under the key 'age'. This key-value design provides rapid data lookup and highly readable code.",
        "visuals": {
            "type": "metaphor_dict",
            "dict_pairs": [
                {"key": "name", "val": "Alice"},
                {"key": "age", "val": "25"}
            ],
            "highlights": ["Key-Value pairs", "curly braces", "un-ordered lookup", "highly association-rich"]
        }
    },
    {
        "id": "s10",
        "title": "Conditionals: Fork in Road",
        "section": "Conditionals",
        "voiceover": "A computer program that simply executes the same instructions in a straight line would be very boring and rigid. To make our programs smart, they must make decisions based on real-world conditions. This is where Conditional Statements come in, functioning exactly like a fork in a hiking trail. In Python, we use 'if', 'elif' (short for else-if), and 'else' statements to control the flow of execution. For example, if you check your bank balance and have enough money, you buy the coffee; otherwise, you go home empty-handed. By evaluating conditions to True or False, our code dynamically chooses which path to follow, making our software intelligent and highly adaptive.",
        "visuals": {
            "type": "metaphor_conditional",
            "condition_expr": "balance >= 5",
            "path_true": "Buy Coffee",
            "path_false": "Go Home",
            "highlights": ["Decision-making", "Fork in the road", "If - Elif - Else", "Logical control flow"]
        }
    },
    {
        "id": "s11",
        "title": "For Loops: Repetitive Tracks",
        "section": "Loops",
        "voiceover": "What if we want to perform the exact same action a hundred times? Typing the same code over and over is exhausting, messy, and error-prone. This is why we use Loops, the automation super-weapons of programming. First, we explore the 'For Loop', which is designed to iterate, or cycle, over a pre-determined collection of items, like a list. Imagine a runner running around a circular sports track. Every loop represents one item in the list. In Python, we write: 'for fruit in fruits:'. Python will grab the first fruit, run the indented block of code, grab the next fruit, run the code again, and automatically stop once the end of the collection is reached.",
        "visuals": {
            "type": "metaphor_loop_for",
            "collection": ["apple", "banana", "cherry"],
            "loop_var": "fruit",
            "highlights": ["Iteration", "Circular track", "Pre-determined counts", "Automatic stopping"]
        }
    },
    {
        "id": "s12",
        "title": "While Loops: Conditional Loops",
        "section": "Loops",
        "voiceover": "The second type of loop is the 'While Loop'. Unlike a For loop that runs a set number of times, a While loop keeps repeating its code block endlessly, *as long as* a specified condition remains 'True'. Imagine driving a bumper car inside an arena. You keep driving forward *while* your front bumper has not crashed into a wall. The moment your bumper hits a wall, the condition becomes 'False' and you immediately stop driving. While loops are extremely useful when you do not know in advance exactly how many times you will need to repeat an action, but you must be careful to avoid infinite loops that crash your computer.",
        "visuals": {
            "type": "metaphor_loop_while",
            "condition": "not crashed",
            "action": "Drive Forward",
            "highlights": ["Endless repetition", "Conditional loop", "While statement", "Avoid infinite loops"]
        }
    },
    {
        "id": "s13",
        "title": "Loops Quiz",
        "section": "Loops",
        "voiceover": "Let us test your understanding of Python loops. Look closely at the code on your screen: 'count = 1', 'while count less than 4', 'print count', and 'count = count + 1'. How many times will the loop print to the screen? This is a fundamental dry run trace that every programmer must master. Watch the circular countdown timer shrink in the center of the screen, analyze the loops counting logic carefully, and identify the correct number of prints before the five seconds run out. Your time starts now.",
        "visuals": {
            "type": "interactive_quiz",
            "sentence": "count=1; while count < 4: print(count); count += 1; How many prints?",
            "options": ["2 times", "3 times", "4 times"],
            "correct": "3 times",
            "timer": 5
        }
    },
    {
        "id": "s14",
        "title": "Functions: The Factory",
        "section": "Functions",
        "voiceover": "As our programs grow in size, writing all of our code in one long, continuous script becomes extremely messy and impossible to manage. To solve this, we use Functions! A function is a reusable block of organized, self-contained code that performs a single, specific task. Think of a function as a magical factory machine. You feed raw materials, called input parameters, into the machine on the left; the gears turn inside to process the materials; and a shiny, completed product, called the return value, pops out of the machine on the right. By wrapping our code inside a function with the 'def' keyword, we can run that complex block of code anywhere in our script with a single line.",
        "visuals": {
            "type": "metaphor_function",
            "func_name": "make_smoothie",
            "inputs": ["banana", "milk"],
            "output": "Smoothie",
            "highlights": ["def keyword", "Input parameters", "Return value", "Reusable block of code"]
        }
    },
    {
        "id": "s15",
        "title": "Object-Oriented Python",
        "section": "OOP",
        "voiceover": "Finally, we explore Object-Oriented Programming, or OOP, which is a powerful way to structure your code to model the real physical world. Imagine you are a factory engineer. You first create a blueprint that defines the structure and behavior of a car. This blueprint is called a 'Class' in Python. Then, using that blueprint, you can manufacture hundreds of actual, physical cars. Each individual car is called an 'Object' or an 'Instance'. In Python, a Class defines the shared attributes, like color and model, and behaviors, called methods, like accelerate and brake, that all objects created from that blueprint will possess.",
        "visuals": {
            "type": "metaphor_oop",
            "class_name": "Car",
            "attributes": ["color", "model"],
            "methods": ["accelerate()", "brake()"],
            "highlights": ["Blueprint (Class)", "Physical Instance (Object)", "Attributes (Data)", "Methods (Functions)"]
        }
    },
    {
        "id": "s16",
        "title": "Outro and Next Steps",
        "section": "OOP",
        "voiceover": "Congratulations! You have successfully completed this Python crash course for beginners. In just thirty minutes, you have mastered the fundamental mechanics of Variables, Data Types, Lists, Dictionaries, Conditionals, Loops, Functions, and Object-Oriented blueprints. You now possess the foundational logical keys to unlock the infinite world of coding. The secret to becoming a master software engineer is consistent practice. Start small: write a simple script to automate your spreadsheets, build a basic terminal-based game, or explore a library like Pygame. The code you write today is the seed for the extraordinary innovations you will build tomorrow. Keep coding, stay incredibly curious, and thank you for joining our masterclass!",
        "visuals": {
            "type": "title_intro",
            "highlights": ["Foundations Mastered", "Keep Coding", "Consistent Practice"]
        }
    }
]
