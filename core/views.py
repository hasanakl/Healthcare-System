import numpy as np
from django.http import JsonResponse
from django.shortcuts import render, redirect
from .models import Medical, User, Ment, Profile
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import auth
from django.shortcuts import render, get_object_or_404
import os
from django.contrib import messages
import joblib as joblib
from django.contrib.auth.hashers import make_password
import re
from django.http import HttpResponse
from django.contrib import messages
from core.models import User
from django.conf import settings


def filter_doctors(request):
    specialty = request.GET.get('specialty', 'all')  # Get 'specialty' parameter from the query string
    if specialty == 'all':
        doctors = Profile.objects.all()
    else:
        doctors = Profile.objects.filter(specialty__iexact=specialty)  # Case-insensitive filtering

    return render(request, 'doctors.html', {'doctors': doctors, 'specialty': specialty})
    
def about(request):
    return render(request, 'about.html', {})

def hospital_search(request):
    context = {
        "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY  # Add your API key in settings.py
    }
    return render(request, "findhospital.html", context)

def doctor_list(request):
    return render(request, 'doctors.html',{})

def home(request):
    return render(request, 'home.html',{})

def registerView(request):
    return render(request, 'register.html',{})

def form(request):
    return render(request, 'appointment_request.html',{})

def terms_of_service(request):
    return render(request, 'terms.html',{})

def privacy(request):
    return render(request, 'privacy.html',{})

def department(request):
    return render(request, 'department.html',{})


def registerUser(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        email_confirm = request.POST.get('email_confirm')
        password = request.POST['password']
        password_confirm = request.POST.get('password_confirm')

        # Validate email confirmation
        if email != email_confirm:
            messages.error(request, 'Emails do not match.')
            return redirect('reg')

        # Validate password confirmation
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return redirect('reg')

        # Validate password length
        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return redirect('reg')

        if not re.search(r'[^a-zA-Z0-9]', password):
            messages.error(request, 'Password must contain at least one special character (e.g., @, #, !, etc.).')
            return redirect('reg')

        # Hash password
        password = make_password(password)

        # Create the user
        try:
            a = User(username=username, email=email, password=password, is_patient=True)
            a.save()
            messages.success(request, 'Account Created Successfully')
            return redirect('reg')
        except Exception as e:
            messages.error(request, f'Failed to Register: {str(e)}')
            return redirect('reg')
    else:
        messages.error(request, 'Failed to Register')
        return redirect('reg')
    
    

def loginView(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            auth.login(request, user)

            # Check if the user is a patient or doctor
            if user.is_patient:
                if not Profile.objects.filter(user_id=user.id).exists():
                    return redirect('create_profile')  # Redirect to patient profile creation
                return redirect('patient')

            elif user.is_doctor:
                if not Profile.objects.filter(user_id=user.id).exists():
                    return redirect('create_doctorprofile')  # Redirect to doctor profile creation
                return redirect('doctor')
        else:
            messages.info(request, 'Invalid username or password')
            return redirect('login')
    else:
        return render(request, 'login.html')


# PATIENT HOME VIEW
def patient_home(request):
    # Fetch general statistics
    doctor = User.objects.filter(is_doctor=True).count()
    patient = User.objects.filter(is_patient=True).count()
    appointment = Ment.objects.filter(approved=True).count()
    medical1 = Medical.objects.filter(medicine='See Doctor').count()
    medical2 = Medical.objects.all().count()
    medical3 = int(medical2) - int(medical1)

    # Get the current user's ID
    user_id = request.user.id

    # Check if the patient has a profile
    user_profile = Profile.objects.filter(user_id=user_id).first()
    if not user_profile:
        context = {
            'profile_status': 'Please Create Profile to Continue',
            'doctor': doctor,
            'ment': appointment,
            'patient': patient,
            'drug': medical3,
        }
        return render(request, 'patient/home.html', context)
    else:
        # Pass the full name from the user's profile
        context = {
            'status': '1',
            'doctor': doctor,
            'ment': appointment,
            'patient': patient,
            'drug': medical3,
            'user_name': user_profile.full_name,  # Fetch full name
        }
        return render(request, 'patient/home.html', context)



# DOCTOR HOME VIEW
@login_required
def doctor_home(request):
    # Fetch general statistics
    doctor = User.objects.filter(is_doctor=True).count()
    patient = User.objects.filter(is_patient=True).count()
    appointment = Ment.objects.filter(approved=True).count()
    medical1 = Medical.objects.filter(medicine='See Doctor').count()
    medical2 = Medical.objects.all().count()
    medical3 = int(medical2) - int(medical1)
    user_id = request.user.id
    disease = Medical.objects.all()
    patients = User.objects.filter(is_patient=True).prefetch_related('profile')

    user_profile = Profile.objects.filter(user_id=user_id).first()
    if not user_profile:
        context = {
            'profile_status': 'Please Create Profile to Continue',
            'doctor': doctor,
            'ment': appointment,
            'patient': patient,
            'drug': medical3,
            'patients': patients,  # Pass patients with profiles
            'disease_records': Medical.objects.all(),
            'disease': disease,  # Pass disease records
    }
        
        return render(request, '    ', context)
    else:
        context = {
            'status': '1',
            'doctor': doctor,
            'ment': appointment,
            'patient': patient,
            'drug': medical3,
            'patients': patients,  # Pass patients with profiles
            'disease_records': Medical.objects.all(),
            'disease': disease,  # Pass disease records
            'user_name': user_profile.full_name,  # Fetch full name

    }
        
        return render(request, 'doctor/home.html', context)

# PATIENT PROFILE CREATION
def create_profile(request):
    if request.method == 'POST':
        # Fetch POST data
        full_name = request.POST['full_name']
        contact_info = request.POST['contact_info']
        birth_date = request.POST['birth_date']
        region = request.POST['region']
        country = request.POST['country']
        gender = request.POST['gender']
        medical_history = request.POST['medical_history']
        allergies = request.POST['allergies']
        medications = request.POST['medications']
        family_history = request.POST['family_history']
        lifestyle = request.POST['lifestyle']
        avatar = request.FILES.get('avatar')  # Handle uploaded file

        # Save patient profile
        Profile.objects.create(
            user_id=request.user.id,
            full_name=full_name,
            contact_info=contact_info,
            birth_date=birth_date,
            gender=gender,
            country=country,
            region=region,
            medical_history=medical_history,
            allergies=allergies,
            medications=medications,
            family_history=family_history,
            lifestyle=lifestyle,
            avatar=avatar,  # Save the uploaded file
        )
        messages.success(request, 'Profile Created Successfully')
        return redirect('patient')
    else:
        context = {'gender': ['Male', 'Female']}
        return render(request, 'patient/create_profile.html', context)


# DOCTOR PROFILE CREATION
def create_doctorprofile(request):
    if request.method == 'POST':
        # Fetch POST data
        full_name = request.POST['full_name']
        contact_info = request.POST['contact_info']
        birth_date = request.POST['birth_date']
        region = request.POST['region']
        country = request.POST['country']
        gender = request.POST['gender']
        specialty = request.POST['specialty']
        license_number = request.POST['license_number']
        experience_years = request.POST['experience_years']
        medical_school = request.POST['medical_school']
        hospital_affiliation = request.POST['hospital_affiliation']
        avatar = request.FILES.get('avatar')  # Handle uploaded file

        # Save doctor profile
        Profile.objects.create(
            user_id=request.user.id,
            full_name=full_name,
            contact_info=contact_info,
            birth_date=birth_date,
            gender=gender,
            country=country,
            region=region,
            specialty=specialty,
            license_number=license_number,
            experience_years=experience_years,
            medical_school=medical_school,
            hospital_affiliation=hospital_affiliation,
            avatar=avatar,  # Save the uploaded file
        )
        messages.success(request, 'Profile Created Successfully')
        return redirect('doctor')
    else:
        context = {'gender': ['Male', 'Female']}
        return render(request, 'doctor/create_doctorprofile.html', context)
    

def diagnosis(request):
    symptoms = ['itching', 'skin_rash', 'nodal_skin_eruptions', 'continuous_sneezing', 'shivering', 'chills', 'joint_pain', 'stomach_pain', 'acidity', 'ulcers_on_tongue', 'muscle_wasting', 'vomiting', 'burning_micturition', 'spotting_ urination', 'fatigue', 'weight_gain', 'anxiety', 'cold_hands_and_feets', 'mood_swings', 'weight_loss', 'restlessness', 'lethargy', 'patches_in_throat', 'irregular_sugar_level', 'cough', 'high_fever', 'sunken_eyes', 'breathlessness', 'sweating', 'dehydration', 'indigestion', 'headache', 'yellowish_skin', 'dark_urine', 'nausea', 'loss_of_appetite', 'pain_behind_the_eyes', 'back_pain', 'constipation', 'abdominal_pain', 'diarrhoea', 'mild_fever', 'yellow_urine', 'yellowing_of_eyes', 'acute_liver_failure', 'fluid_overload', 'swelling_of_stomach', 'swelled_lymph_nodes', 'malaise', 'blurred_and_distorted_vision', 'phlegm', 'throat_irritation', 'redness_of_eyes', 'sinus_pressure', 'runny_nose', 'congestion', 'chest_pain', 'weakness_in_limbs', 'fast_heart_rate', 'pain_during_bowel_movements', 'pain_in_anal_region', 'bloody_stool', 'irritation_in_anus', 'neck_pain', 'dizziness', 'cramps', 'bruising', 'obesity', 'swollen_legs', 'swollen_blood_vessels', 'puffy_face_and_eyes', 'enlarged_thyroid',
                'brittle_nails', 'swollen_extremeties', 'excessive_hunger', 'extra_marital_contacts', 'drying_and_tingling_lips', 'slurred_speech', 'knee_pain', 'hip_joint_pain', 'muscle_weakness', 'stiff_neck', 'swelling_joints', 'movement_stiffness', 'spinning_movements', 'loss_of_balance', 'unsteadiness', 'weakness_of_one_body_side', 'loss_of_smell', 'bladder_discomfort', 'foul_smell_of urine', 'continuous_feel_of_urine', 'passage_of_gases', 'internal_itching', 'toxic_look_(typhos)', 'depression', 'irritability', 'muscle_pain', 'altered_sensorium', 'red_spots_over_body', 'belly_pain', 'abnormal_menstruation', 'dischromic _patches', 'watering_from_eyes', 'increased_appetite', 'polyuria', 'family_history', 'mucoid_sputum', 'rusty_sputum', 'lack_of_concentration', 'visual_disturbances', 'receiving_blood_transfusion', 'receiving_unsterile_injections', 'coma', 'stomach_bleeding', 'distention_of_abdomen', 'history_of_alcohol_consumption', 'fluid_overload', 'blood_in_sputum', 'prominent_veins_on_calf', 'palpitations', 'painful_walking', 'pus_filled_pimples', 'blackheads', 'scurring', 'skin_peeling', 'silver_like_dusting', 'small_dents_in_nails', 'inflammatory_nails', 'blister', 'red_sore_around_nose', 'yellow_crust_ooze']
    symptoms = sorted(symptoms)
    context = {'symptoms': symptoms, 'status': '1'}
    return render(request, 'patient/diagnosis.html', context)

@csrf_exempt
def MakePredict(request):
    s1 = request.POST.get('s1')
    s2 = request.POST.get('s2')
    s3 = request.POST.get('s3')
    s4 = request.POST.get('s4')
    s5 = request.POST.get('s5')

    id = request.POST.get('id')

    list_b = [s1, s2, s3, s4, s5]
    print(list_b)

    list_a = ['itching', 'skin_rash', 'nodal_skin_eruptions', 'continuous_sneezing', 'shivering', 'chills', 'joint_pain', 'stomach_pain', 'acidity', 'ulcers_on_tongue', 'muscle_wasting', 'vomiting', 'burning_micturition', 'spotting_ urination', 'fatigue', 'weight_gain', 'anxiety', 'cold_hands_and_feets', 'mood_swings', 'weight_loss', 'restlessness', 'lethargy', 'patches_in_throat', 'irregular_sugar_level', 'cough', 'high_fever', 'sunken_eyes', 'breathlessness', 'sweating', 'dehydration', 'indigestion', 'headache', 'yellowish_skin', 'dark_urine', 'nausea', 'loss_of_appetite', 'pain_behind_the_eyes', 'back_pain', 'constipation', 'abdominal_pain', 'diarrhoea', 'mild_fever', 'yellow_urine', 'yellowing_of_eyes', 'acute_liver_failure', 'fluid_overload', 'swelling_of_stomach', 'swelled_lymph_nodes', 'malaise', 'blurred_and_distorted_vision', 'phlegm', 'throat_irritation', 'redness_of_eyes', 'sinus_pressure', 'runny_nose', 'congestion', 'chest_pain', 'weakness_in_limbs', 'fast_heart_rate', 'pain_during_bowel_movements', 'pain_in_anal_region', 'bloody_stool', 'irritation_in_anus', 'neck_pain', 'dizziness', 'cramps', 'bruising', 'obesity', 'swollen_legs', 'swollen_blood_vessels', 'puffy_face_and_eyes', 'enlarged_thyroid',
              'brittle_nails', 'swollen_extremeties', 'excessive_hunger', 'extra_marital_contacts', 'drying_and_tingling_lips', 'slurred_speech', 'knee_pain', 'hip_joint_pain', 'muscle_weakness', 'stiff_neck', 'swelling_joints', 'movement_stiffness', 'spinning_movements', 'loss_of_balance', 'unsteadiness', 'weakness_of_one_body_side', 'loss_of_smell', 'bladder_discomfort', 'foul_smell_of urine', 'continuous_feel_of_urine', 'passage_of_gases', 'internal_itching', 'toxic_look_(typhos)', 'depression', 'irritability', 'muscle_pain', 'altered_sensorium', 'red_spots_over_body', 'belly_pain', 'abnormal_menstruation', 'dischromic _patches', 'watering_from_eyes', 'increased_appetite', 'polyuria', 'family_history', 'mucoid_sputum', 'rusty_sputum', 'lack_of_concentration', 'visual_disturbances', 'receiving_blood_transfusion', 'receiving_unsterile_injections', 'coma', 'stomach_bleeding', 'distention_of_abdomen', 'history_of_alcohol_consumption', 'fluid_overload', 'blood_in_sputum', 'prominent_veins_on_calf', 'palpitations', 'painful_walking', 'pus_filled_pimples', 'blackheads', 'scurring', 'skin_peeling', 'silver_like_dusting', 'small_dents_in_nails', 'inflammatory_nails', 'blister', 'red_sore_around_nose', 'yellow_crust_ooze']
    list_c = []
    for x in range(0, len(list_a)):

        list_c.append(0)

    for z in range(0, len(list_a)):
        for k in list_b:
            if (k == list_a[z]):
                list_c[z] = 1
    test = list_c
    test = np.array(test)
    test = np.array(test).reshape(1, -1)
    print(test.shape)

    clf = joblib.load('healthcare/model/decision_tree.pkl')
    prediction = clf.predict(test)
    result = prediction[0]
    a = Medical(s1=s1, s2=s2, s3=s3, s4=s4, s5=s5,
                disease=result, patient_id=id)
    a.save()

    return JsonResponse({'status': result})

def patient_result(request):
    user_id = request.user.id
    disease = Medical.objects.all().filter(patient_id=user_id)
    context = {'disease': disease, 'status': '1'}

    return render(request, 'patient/result.html', context)

def doctor_commend(request):
    disease = Medical.objects.all()
    context = {'disease': disease, 'status': '1'}
    
    return render(request, 'doctor/result.html', context)

@csrf_exempt
def MakeMent(request):
    disease = request.POST.get('disease')
    userid = request.POST.get('userid')

    try:
        check_medical = Ment.objects.filter(medical_id=disease).exists()
        if (check_medical == False):
            a = Ment(medical_id=disease, patient_id=userid)
            a.save()
            return JsonResponse({'status': 'saved'})
        else:
            print('Appointment Exist')
            return JsonResponse({'status': 'exist'})
    except Exception as e:
        return JsonResponse({'status': 'error'})

def patient_ment(request):
    user_id = request.user.id
    appointment = Ment.objects.all().filter(patient_id=user_id)
    context = {'ment': appointment, 'status': '1'}
    return render(request, 'patient/ment.html', context)

def logoutView(request):
    logout(request)
    return redirect('login')


def patient_profile(request, patient_id):
    # Get the patient profile based on the patient_id
    patient = get_object_or_404(User, id=patient_id)
    
    # Get the diseases related to this patient
    diseases = Medical.objects.filter(patient=patient)
    
    # Fetch the doctor count, appointment count, and medical records counts
    doctor_count = User.objects.filter(is_doctor=True).count()
    appointment_count = Ment.objects.filter(approved=True).count()
    medical_see_doctor_count = Medical.objects.filter(medicine='See Doctor').count()
    medical_all_count = Medical.objects.all().count()
    medical_remaining_count = medical_all_count - medical_see_doctor_count
    
    if request.method == 'POST':
        disease_id = request.POST.get('disease')
        disease_by_doctor = request.POST.get('disease_by_doctor')
        
        # Ensure a disease is selected and diagnosis is provided
        if disease_id and disease_by_doctor:
            # Retrieve the disease object
            disease_to_update = Medical.objects.get(id=disease_id, patient=patient)
            
            # Update the 'disease_by_doctor' field with the provided diagnosis
            disease_to_update.disease_by_doctor = disease_by_doctor
            disease_to_update.save()  # Save the changes
            
            # Redirect to the patient profile page (or another page)
            return redirect('patient_profile', patient_id=patient.id)
        else:
            # If no disease selected or diagnosis provided, show an error
            return HttpResponse("Please select a disease and provide a diagnosis.", status=400)
    
    # Fetch all patients with their profiles
    patients = User.objects.filter(is_patient=True).prefetch_related('profile')
    
    # Prepare context data for rendering
    context = {
        'doctor_count': doctor_count,
        'appointment_count': appointment_count,
        'patient': patient,
        'patients': patients,
        'medical_remaining_count': medical_remaining_count,
        'disease_records': Medical.objects.all(),
        'disease': diseases,  # Pass diseases related to the current patient
        'selected_disease_id': None,  # Initially, no disease is selected
    }

    return render(request, 'doctor/patient_profile.html', context)



@login_required
@csrf_exempt
def MakeMend(request):
    disease = request.POST.get('disease')
    userid = request.POST.get('userid')

    print('Disease ID', disease)
    print('User ID is', userid)

    patient_id = Medical.objects.filter(
        pk=disease).values_list('patient_id', flat=True)
    patient_id = list(patient_id)
    patient_id = patient_id[0]
    disease_id = disease

    dob = Profile.objects.filter(
        user_id=patient_id).values_list('birth_date', flat=True)
    dob = list(dob)
    dob = dob[0]
    print('Date of birth is', dob)
    dob = str(dob)
    dob = dob[0:4]
    print('New Date of birth is', dob)
    dob = int(dob)
    age = 2021 - dob
    print('Patient Age is', age)

    gender = Profile.objects.filter(
        user_id=patient_id).values_list('gender', flat=True)
    gender = list(gender)
    gender = gender[0]
    print('Patient Gender is', gender)

    if gender == 'Male':
        sex = 1
    else:
        sex = 0

    print('Patient Sex is', sex)

    sick = Medical.objects.filter(pk=disease).values_list('disease', flat=True)
    sick = list(sick)
    sick = sick[0]
    sick = str(sick)

    print('Patient Disease Diagnosed is', sick)

    disease_list = ['Acne', 'Allergy', 'Diabetes', 'Fungal infection',
                    'Urinary tract infection', 'Malaria', 'Malaria', 'Migraine', 'Hepatitis B', 'AIDS']

    disease_dict = {'Acne': 0, 'Allergy': 1, 'Diabetes': 2, 'Fungal infection': 3,
                    'Urinary tract infection': 4, 'Malaria': 5, 'Malaria': 6, 'Migraine': 7, 'Hepatitis B': 8, 'AIDS': 9}

    if sick in disease_list:
        print('AI Got Drug For This Disease')
        print(disease_dict.get(sick))
        new_sick = disease_dict.get(sick)

        test = [new_sick, sex, age]
        print(test)
        test = np.array(test)
        print(test.shape)
        test = np.array(test).reshape(1, -1)
        print(test.shape)

        clf=joblib.load('healthcare/model/medical_rf.pkl')
        prediction = clf.predict(test)
        prediction = prediction[0]
        print('Predicted Disease Is', prediction)

        try:
            check_medical = Medical.objects.filter(patient_id=disease).exists()
            if(check_medical == False):
                Medical.objects.filter(pk=disease).update(medicine=prediction)
                return JsonResponse({'status': 'recommended'})
            else:
                print('Drug Exist')
            return JsonResponse({'status': 'exist'})
        except Exception as e:
            print(e)
    else:
        print('AI Can Not Recommend Drug')
        Medical.objects.filter(pk=disease).update(medicine='See Doctor')
        return JsonResponse({'status': 'not is store'})

@login_required
def doctor_ment(request):
    user_id = request.user.id
    appointment = Ment.objects.all()
    context = {'ment': appointment, 'status': '1'}
    return render(request, 'doctor/ment.html', context)

@login_required
@csrf_exempt
def SaveMent(request):
    pk = request.POST.get('pk')
    day = request.POST.get('day')
    time = request.POST.get('time')

    disease = Ment.objects.filter(pk=pk).exists()
    print(disease)
    user_id = request.user.id

    try:
        check_ment = Ment.objects.filter(pk=pk).exists()
        if(check_ment == True):
            Ment.objects.filter(id=pk).update(
                approved=True, ment_day=day, time=time, doctor_id=user_id)
            return JsonResponse({'status': 'Appointment Set'})
        else:
            print('Appointment Not Exist')
            return JsonResponse({'status': 'not exist'})
    except Exception as e:
        print(e)
        return JsonResponse({'status': 'error'})



@login_required
def patienttable(request):
    # Fetch patient profiles and disease records
    patients = User.objects.filter(is_patient=True).prefetch_related('profile')
    disease_records = Medical.objects.all()  # Adjust query as needed

    context = {
        'patients': patients,
        'disease_records': disease_records,
        'disease': disease_records,  # Pass disease for table rows
    }
    return render(request, 'doctor/patient_table.html', context)


@login_required
def patienttable(request):
    # Fetch patient profiles and disease records
    patients = User.objects.filter(is_patient=True).prefetch_related('profile')
    disease_records = Medical.objects.select_related('checked_by', 'patient')  # Fetch related data efficiently

    # Handle marking as checked (POST request)
    if request.method == 'POST':
        record_id = request.POST.get('record_id')
        try:
            record = Medical.objects.get(id=record_id)
            record.checked_by = request.user  # Assign the current doctor
            record.save()
            # messages.success(request, f"Record {record_id} marked as checked by {request.user.username}.")
        except Medical.DoesNotExist:
            messages.error(request, "Record not found.")

    context = {
        'patients': patients,
        'disease_records': disease_records,
        'disease': disease_records,
    }
    return render(request, 'doctor/patient_table.html', context)

