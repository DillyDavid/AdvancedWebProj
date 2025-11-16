def about_view(request):
    return render(request, 'core/about.html')
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from .models import ToolResource, Feedback, UserProfile, CaseStudy, QuizQuestion, QuizAnswer, QuizAttempt
from .forms import FeedbackForm, CaseStudyForm
from django.contrib import messages
from .models import ToolResource, UserProfile
from .forms import FeedbackForm
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

def home(request):
    # Static data for response highlights
    response_highlights = [
        {
            'title': 'Rapid Detection',
            'description': 'Quickly identify and assess security incidents to minimize impact and damage.'
        },
        {
            'title': 'Effective Containment',
            'description': 'Isolate threats and prevent lateral movement within your network infrastructure.'
        },
        {
            'title': 'Complete Recovery',
            'description': 'Restore systems and operations while implementing lessons learned for future preparedness.'
        }
    ]
    
    # Static data for incident response phases
    phases = [
        {
            'title': 'Preparation',
            'description': 'Establish policies, procedures, and response capabilities.',
            'icon': 'clipboard-list'
        },
        {
            'title': 'Detection & Analysis',
            'description': 'Identify and analyze potential security incidents.',
            'icon': 'search'
        },
        {
            'title': 'Containment & Recovery',
            'description': 'Contain the incident and restore normal operations.',
            'icon': 'shield-alt'
        }
    ]
    
    context = {
        'response_highlights': response_highlights,
        'phases': phases
    }
    return render(request, 'core/home.html', context)  



def toolsresources(request):
    tools = ToolResource.objects.all()
    case_studies = CaseStudy.objects.filter(is_approved=True)
    
    if request.method == 'POST' and request.user.is_authenticated:
        form = CaseStudyForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                case_study = form.save(commit=False)
                case_study.uploaded_by = request.user
                case_study.save()
                messages.success(request, 'Case study uploaded successfully! It will be reviewed before being published.')
                return redirect('tools_resources')
            except Exception as e:
                messages.error(request, f'Error uploading case study: {str(e)}')
        else:
            # Form is not valid, show errors
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = CaseStudyForm()
    
    return render(request, 'core/tools-resources.html', {
        'tools': tools,
        'case_studies': case_studies,
        'form': form
    })

def feedback_view(request):
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = FeedbackForm()
    return render(request, 'core/feedback.html', {'form': form})

def common_threats(request):
    return render(request, 'core/common_threats.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, 'Welcome back! You have been successfully logged in.')
            return redirect('profile')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    
    return render(request, 'core/login.html')

def register_view(request):
    if request.method == 'POST':
        first_name = request.POST['first_name']
        last_name = request.POST['last_name']
        username = request.POST['username']
        email = request.POST['email']
        password1 = request.POST['password1']
        password2 = request.POST['password2']
        role = request.POST.get('role', 'student')  # Default to student if not provided
        
        # Basic validation
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'core/register.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'core/register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'core/register.html')
        
        if role not in ['student', 'it_professional']:
            messages.error(request, 'Please select a valid role.')
            return render(request, 'core/register.html')
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=first_name,
            last_name=last_name
        )
        
        # Create user profile with selected role
        UserProfile.objects.create(user=user, role=role)
        
        messages.success(request, 'Account created successfully! You can now log in.')
        return redirect('login')
    
    return render(request, 'core/register.html')

@login_required
def profile_view(request):
    # Get or create user profile
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    # Get user's case studies
    user_case_studies = CaseStudy.objects.filter(uploaded_by=request.user)
    
    # Get user's quiz attempts
    quiz_attempts = QuizAttempt.objects.filter(user=request.user).order_by('-completed_at')
    
    # Calculate quiz statistics
    total_attempts = quiz_attempts.count()
    if total_attempts > 0:
        latest_attempt = quiz_attempts.first()
        average_score = sum(attempt.percentage_score for attempt in quiz_attempts) / total_attempts
        best_score = max(attempt.percentage_score for attempt in quiz_attempts)
    else:
        latest_attempt = None
        average_score = 0
        best_score = 0
    
    # Calculate user stats
    user_stats = {
        'feedback_count': 0,  # Placeholder since Feedback model doesn't have user relationship
        'case_studies_count': user_case_studies.count(),
        'approved_case_studies': user_case_studies.filter(is_approved=True).count(),
        'pending_case_studies': user_case_studies.filter(is_approved=False).count(),
        'member_since': request.user.date_joined,
        'role': user_profile.get_role_display(),  # Use display value instead of raw value
        'quiz_attempts': total_attempts,
        'average_quiz_score': round(average_score, 2),
        'best_quiz_score': round(best_score, 2),
    }
    
    context = {
        'user_profile': user_profile,
        'user_stats': user_stats,
        'user_case_studies': user_case_studies,
        'quiz_attempts': quiz_attempts[:5],  # Show last 5 attempts
        'latest_attempt': latest_attempt,
    }
    return render(request, 'core/profile.html', context)
    
 
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('home')


def simulator_view(request):
    """View for the cybersecurity quiz simulator"""
    questions = QuizQuestion.objects.all().order_by('?')[:10]  # Random 10 questions
    
    # If no questions exist, create some default ones
    if not questions.exists():
        create_default_questions()
        questions = QuizQuestion.objects.all().order_by('?')[:10]
    
    # Prepare questions data for JavaScript
    questions_data = []
    for question in questions:
        question_data = {
            'id': question.id,
            'question': question.question_text,
            'difficulty': question.difficulty,
            'answers': []
        }
        
        # Get all answers for this question
        answers = QuizAnswer.objects.filter(question=question)
        for answer in answers:
            question_data['answers'].append({
                'id': answer.id,
                'text': answer.answer_text,
                'is_correct': answer.is_correct
            })
        
        questions_data.append(question_data)
    
    context = {
        'questions': questions,
        'questions_json': json.dumps(questions_data),
    }
    return render(request, 'core/simulator.html', context)


@login_required
def submit_quiz(request):
    """Handle quiz submission and calculate score"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            score = data.get('score', 0)
            total_questions = data.get('total_questions', 0)
            percentage_score = data.get('percentage_score', 0)
            time_taken = data.get('time_taken', 0)
            
            print(f"Quiz submission data: {data}")  # Debug print
            
            # Save quiz attempt if user is authenticated
            if request.user.is_authenticated:
                try:
                    quiz_attempt = QuizAttempt.objects.create(
                        user=request.user,
                        score=score,
                        total_questions=total_questions,
                        percentage_score=percentage_score,
                        time_taken=time_taken
                    )
                    
                    print(f"Quiz attempt created successfully: ID {quiz_attempt.id}")  # Debug print
                    
                    return JsonResponse({
                        'success': True,
                        'score': score,
                        'total': total_questions,
                        'percentage': percentage_score,
                        'attempt_id': quiz_attempt.id,
                        'message': 'Quiz results saved successfully!'
                    })
                except Exception as e:
                    print(f"Error creating quiz attempt: {e}")  # Debug print
                    return JsonResponse({
                        'success': False, 
                        'error': f'Error saving quiz attempt: {str(e)}'
                    })
            else:
                return JsonResponse({
                    'success': False, 
                    'error': 'User not authenticated'
                })
            
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")  # Debug print
            return JsonResponse({'success': False, 'error': 'Invalid JSON data'})
        except Exception as e:
            print(f"General error in submit_quiz: {e}")  # Debug print
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


def create_default_questions():
    """Create some default cybersecurity questions"""
    # Check if questions already exist
    if QuizQuestion.objects.exists():
        return
    
    questions_data = [
        {
            'question': 'What does the acronym "CIA" stand for in cybersecurity?',
            'answers': [
                ('Confidentiality, Integrity, Availability', True),
                ('Central Intelligence Agency', False),
                ('Computer Information Access', False),
                ('Cyber Investigation Authority', False)
            ],
            'difficulty': 'beginner',
            'category': 'Fundamentals'
        },
        {
            'question': 'Which of the following is considered a social engineering attack?',
            'answers': [
                ('SQL Injection', False),
                ('Phishing', True),
                ('Buffer Overflow', False),
                ('DDoS Attack', False)
            ],
            'difficulty': 'beginner',
            'category': 'Social Engineering'
        },
        {
            'question': 'What is the first step in the incident response process?',
            'answers': [
                ('Containment', False),
                ('Preparation', True),
                ('Recovery', False),
                ('Lessons Learned', False)
            ],
            'difficulty': 'intermediate',
            'category': 'Incident Response'
        },
        {
            'question': 'Which tool is commonly used for network packet analysis?',
            'answers': [
                ('Nmap', False),
                ('Wireshark', True),
                ('Metasploit', False),
                ('John the Ripper', False)
            ],
            'difficulty': 'intermediate',
            'category': 'Tools'
        },
        {
            'question': 'What does SIEM stand for?',
            'answers': [
                ('Security Information and Event Management', True),
                ('System Integration and Error Monitoring', False),
                ('Software Installation and Execution Manager', False),
                ('Secure Internet Exchange Module', False)
            ],
            'difficulty': 'intermediate',
            'category': 'Security Tools'
        },
        {
            'question': 'Which of these is NOT a type of malware?',
            'answers': [
                ('Trojan', False),
                ('Ransomware', False),
                ('Firewall', True),
                ('Rootkit', False)
            ],
            'difficulty': 'beginner',
            'category': 'Malware'
        },
        {
            'question': 'What is the primary purpose of a honeypot?',
            'answers': [
                ('To store encrypted data', False),
                ('To attract and detect attackers', True),
                ('To backup critical files', False),
                ('To monitor employee activities', False)
            ],
            'difficulty': 'advanced',
            'category': 'Defense'
        },
        {
            'question': 'Which protocol is considered more secure for web communications?',
            'answers': [
                ('HTTP', False),
                ('HTTPS', True),
                ('FTP', False),
                ('Telnet', False)
            ],
            'difficulty': 'beginner',
            'category': 'Network Security'
        },
        {
            'question': 'What does APT stand for in cybersecurity?',
            'answers': [
                ('Advanced Persistent Threat', True),
                ('Automated Protection Tool', False),
                ('Application Performance Testing', False),
                ('Active Penetration Testing', False)
            ],
            'difficulty': 'advanced',
            'category': 'Threats'
        },
        {
            'question': 'Which of the following is a key principle of Zero Trust security?',
            'answers': [
                ('Trust but verify', False),
                ('Never trust, always verify', True),
                ('Trust all internal users', False),
                ('Verify only external users', False)
            ],
            'difficulty': 'advanced',
            'category': 'Security Architecture'
        }
    ]
    
    try:
        for q_data in questions_data:
            question = QuizQuestion.objects.create(
                question_text=q_data['question'],
                difficulty=q_data['difficulty'],
                category=q_data['category']
            )
            
            for answer_text, is_correct in q_data['answers']:
                QuizAnswer.objects.create(
                    question=question,
                    answer_text=answer_text,
                    is_correct=is_correct
                )
        print(f"Successfully created {len(questions_data)} quiz questions")
    except Exception as e:
        print(f"Error creating default questions: {e}")
