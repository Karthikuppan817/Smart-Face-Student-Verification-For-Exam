# main.py
import os
from flask import Flask, render_template, Response, redirect, request, session, abort, url_for
from camera import VideoCamera
from camera2 import VideoCamera2
import cv2
import csv
from flask_mail import Mail, Message
from flask import send_file
import numpy as np
import shutil
import datetime
import time
import PIL.Image
from PIL import Image
from PIL import Image, ImageDraw, ImageFont
import imagehash
import mysql.connector
from werkzeug.utils import secure_filename
import pdfkit
from jinja2 import Environment, FileSystemLoader

from mtcnn import MTCNN
import tensorflow as tf
from tensorflow.keras.models import load_model
from skimage.feature import local_binary_pattern
import urllib.request
import urllib.parse
from urllib.request import urlopen
mydb = mysql.connector.connect(
  host="localhost",
  user="root",
  password="",
  charset="utf8",
  database="face_ticket"

)
app = Flask(__name__)
app.secret_key = 'abcdef'

UPLOAD_FOLDER = 'static/upload'
ALLOWED_EXTENSIONS = { 'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
##email
mail_settings = {
    "MAIL_SERVER": 'smtp.gmail.com',
    "MAIL_PORT": 465,
    "MAIL_USE_TLS": False,
    "MAIL_USE_SSL": True,
    "MAIL_USERNAME": "stegofaceidissuer@gmail.com",
    "MAIL_PASSWORD": "pwxzxzkmnyygrakr"
}

app.config.update(mail_settings)
mail = Mail(app)
#######


@app.route('/')
def index():
    ff=open("det.txt","w")
    ff.write("1")
    ff.close()

    ff1=open("photo.txt","w")
    ff1.write("1")
    ff1.close()

    ff11=open("img.txt","w")
    ff11.write("1")
    ff11.close()

    ff=open("person.txt","w")
    ff.write("")
    ff.close()
    return render_template('web/index.html')

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/login_admin', methods=['GET', 'POST'])
def login_admin():
    msg=""
    if request.method=='POST':
        uname=request.form['uname']
        pwd=request.form['pass']
        cursor = mydb.cursor()
        cursor.execute('SELECT * FROM fe_admin WHERE username = %s AND password = %s', (uname, pwd))
        account = cursor.fetchone()
        if account:
            #session['loggedin'] = True
            #session['username'] = account['username']
            # Redirect to home page
            return redirect(url_for('admin'))
        else:
            # Account doesnt exist or username/password incorrect
            msg = 'Incorrect username/password!'
    return render_template('web/login_admin.html',msg=msg)

@app.route('/login_hod', methods=['GET', 'POST'])
def login_hod():
    msg=""
    if request.method=='POST':
        uname=request.form['uname']
        pwd=request.form['pass']
        cursor = mydb.cursor()
        cursor.execute("SELECT * FROM fe_staff WHERE uname = %s AND pass = %s && stype='HOD'", (uname, pwd))
        account = cursor.fetchone()
        if account:
            #session['loggedin'] = True
            session['username'] = uname
            # Redirect to home page
            return redirect(url_for('hod_home'))
        else:
            # Account doesnt exist or username/password incorrect
            msg = 'Incorrect username/password!'
    return render_template('web/login_hod.html',msg=msg)


@app.route('/login_staff', methods=['GET', 'POST'])
def login_staff():
    msg=""
    if request.method=='POST':
        uname=request.form['uname']
        pwd=request.form['pass']
        cursor = mydb.cursor()
        cursor.execute("SELECT * FROM fe_staff WHERE uname = %s AND pass = %s && stype='Invigilator'", (uname, pwd))
        account = cursor.fetchone()
        if account:
            #session['loggedin'] = True
            session['username'] = uname
            # Redirect to home page
            return redirect(url_for('staff_home'))
        else:
            # Account doesnt exist or username/password incorrect
            msg = 'Incorrect username/password!'
    return render_template('web/login_staff.html',msg=msg)


@app.route('/admin',methods=['POST','GET'])
def admin():
    data=[]
    act=request.args.get("act")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_register")
    data = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    mycursor.execute("SELECT distinct(year) FROM fe_register")
    value2 = mycursor.fetchall()

    if request.method=='POST':
        dept=request.form['dept']
        year=request.form['year']
        if dept!="" and year!="":
            mycursor.execute("SELECT * FROM fe_register where dept=%s && year=%s",(dept,year))
            data = mycursor.fetchall()
    else:
        mycursor.execute("SELECT * FROM fe_register")
        data = mycursor.fetchall()

    ###
    if act=="del":
        did=request.args.get("did")

        mycursor.execute("delete from fe_register where id=%s",(did,))
        mydb.commit()
        return redirect(url_for('admin')) 
    ###
        
    return render_template('admin.html',data=data,value1=value1,value2=value2)

@app.route('/admin2',methods=['POST','GET'])
def admin2():
    act=request.args.get("act")
    mycursor = mydb.cursor()
    
    mycursor.execute("SELECT * FROM train_data")
    value = mycursor.fetchall()

    ###
    if act=="del":
        did=request.args.get("did")

        mycursor.execute("SELECT count(*) FROM vt_face where vid=%s",(did,))
        cn = mycursor.fetchone()[0]
        if cn>0:
            mycursor.execute("SELECT * FROM vt_face where vid=%s",(did,))
            dd = mycursor.fetchall()
            for ds in dd:
                os.remove("static/frame/"+ds[2])
                os.remove("images_db/"+ds[2])

            mycursor.execute("delete from vt_face where vid=%s",(did,))
            mydb.commit()
                
        
        mycursor.execute("delete from train_data where id=%s",(did,))
        mydb.commit()
        return redirect(url_for('admin')) 
    ###
        
    return render_template('admin2.html',value=value)


@app.route('/home', methods=['GET', 'POST'])
def home():
    return render_template('home.html')




@app.route('/add_student', methods=['GET', 'POST'])
def add_student():
    #import student
    msg=""
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()
    
    if request.method=='POST':
        name=request.form['name']
        gender=request.form['gender']
        dob=request.form['dob']
        mobile=request.form['mobile']
        email=request.form['email']
        address=request.form['address']
        aadhar=request.form['aadhar']
        regno=request.form['regno']
        dept=request.form['dept']
        year=request.form['year']
        

        mycursor.execute("SELECT count(*) FROM fe_register where regno=%s",(regno,))
        cnt = mycursor.fetchone()[0]

        if cnt==0:
            mycursor.execute("SELECT max(id)+1 FROM fe_register")
            maxid = mycursor.fetchone()[0]
            if maxid is None:
                maxid=1

                
            sql = "INSERT INTO fe_register(id,name,mobile,email,address,aadhar,regno,dept,year,gender,dob) VALUES (%s, %s, %s, %s, %s, %s,%s, %s, %s, %s,%s)"
            val = (maxid,name,mobile,email,address,aadhar,regno,dept,year,gender,dob)
            mycursor.execute(sql, val)
            mydb.commit()            
            return redirect(url_for('add_photo',vid=maxid)) 
        else:        
      
            msg='fail'

            
    return render_template('add_student.html',msg=msg,value1=value1)

@app.route('/add_staff',methods=['POST','GET'])
def add_staff():
    msg=""
    act=""
    mess=""
    email=""
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    mycursor.execute("SELECT distinct(year) FROM fe_register")
    value2 = mycursor.fetchall()
    
    if request.method=='POST':
        
        uname=request.form['uname']
        name=request.form['name']       
        mobile=request.form['mobile']
        email=request.form['email']
        location=request.form['location']        
        pass1=request.form['pass']
        stype=request.form['stype']
        dept=request.form['dept']
       
        now = datetime.datetime.now()
        rdate=now.strftime("%d-%m-%Y")
        mycursor = mydb.cursor()

        mycursor.execute("SELECT count(*) FROM fe_staff where uname=%s",(uname, ))
        cnt = mycursor.fetchone()[0]
        if cnt==0:
            mycursor.execute("SELECT max(id)+1 FROM fe_staff")
            maxid = mycursor.fetchone()[0]
            if maxid is None:
                maxid=1
            sql = "INSERT INTO fe_staff(id, name, mobile, email, location,  uname, pass,stype,rdate,dept) VALUES (%s, %s, %s, %s, %s, %s, %s,%s,%s,%s)"
            val = (maxid, name, mobile, email, location, uname, pass1,stype,rdate,dept)
            
            
            mycursor.execute(sql, val)
            mydb.commit()

            msg="success"
            mess="Dear "+name+", Staff ID: "+uname+" ("+stype+"), Password: "+pass1
            print(mycursor.rowcount, "record inserted.")
           
        else:
            msg="fail"
            
    return render_template('add_staff.html',msg=msg,act=act,value1=value1,value2=value2,mess=mess,email=email)



@app.route('/view_fees',methods=['POST','GET'])
def view_fees():
    msg=""
    data=[]
    act=request.args.get("act")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_register")
    data = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    mycursor.execute("SELECT distinct(year) FROM fe_register")
    value2 = mycursor.fetchall()

    if request.method=='POST':
        dept=request.form['dept']
        year=request.form['year']
        if dept!="" and year!="":
            mycursor.execute("SELECT * FROM fe_register where dept=%s && year=%s",(dept,year))
            data = mycursor.fetchall()
    else:
        mycursor.execute("SELECT * FROM fe_register")
        data = mycursor.fetchall()

    return render_template('view_fees.html',msg=msg, data=data,value1=value1,value2=value2)

@app.route('/edit_fees',methods=['POST','GET'])
def edit_fees():
    msg=""
    data=[]
    act=request.args.get("act")
    sid=request.args.get("sid")
    
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_register where id=%s",(sid,))
    data = mycursor.fetchone()


    if request.method=='POST':
        tot=request.form['tot']
        paid=request.form['paid']

        bal=int(tot)-int(paid)

        mycursor.execute("update fe_register set total_fees=%s,paid=%s,balance=%s where id=%s",(tot,paid,bal,sid))
        mydb.commit()
        msg="ok"
       

    return render_template('edit_fees.html',msg=msg,data=data)

@app.route('/edit_clg',methods=['POST','GET'])
def edit_clg():
    msg=""
    data=[]
    act=request.args.get("act")
    sid=request.args.get("sid")
    
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_admin")
    data = mycursor.fetchone()


    if request.method=='POST':
        college=request.form['college']
       

        mycursor.execute("update fe_admin set college=%s",(college,))
        mydb.commit()
        msg="ok"
       

    return render_template('edit_clg.html',msg=msg,data=data)

@app.route('/view_subject',methods=['POST','GET'])
def view_subject():
    msg=""
    data=[]
    st="1"
    act=request.args.get("act")
    mycursor = mydb.cursor()


    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()



    if request.method=='POST':
        dept=request.form['dept']
        semester=request.form['semester']
        if dept!="" and semester!="":
            mycursor.execute("SELECT * FROM fe_subject where dept=%s && semester=%s",(dept,semester))
            data = mycursor.fetchall()
    else:
        mycursor.execute("SELECT * FROM fe_subject order by dept,semester")
        data = mycursor.fetchall()

    if act=="del":
        did=request.args.get("did")
        mycursor.execute("delete from fe_subject where id=%s",(did,))
        mydb.commit()
        return redirect(url_for('view_subject'))
    

    return render_template('view_subject.html',msg=msg,value1=value1,act=act,data=data,st=st)

@app.route('/edit_subject',methods=['POST','GET'])
def edit_subject():
    msg=""
    data=[]
    act=request.args.get("act")
    sid=request.args.get("sid")
    
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_subject where id=%s",(sid,))
    ds = mycursor.fetchone()
    
    dt=[]
    dt.append(ds[0])
    dt.append(ds[1])
    dt.append(ds[2])
    dt.append(ds[3])
    dt.append(ds[4])

    d1=ds[6].split("-")
    d11=d1[2]+"-"+d1[1]+"-"+d1[0]
    dt.append(d11)
   

    print(dt)


    if request.method=='POST':
        scode=request.form['scode']
        subject=request.form['subject']
        exam_date=request.form['exam_date']

        d2=exam_date.split("-")
        d22=d2[2]+"-"+d2[1]+"-"+d2[0]

        mycursor.execute("update fe_subject set scode=%s,subject=%s,exam_date=%s where id=%s",(scode,subject,d22,sid))
        mydb.commit()
        msg="ok"

    if act=="del":
        did=request.args.get("did")
        mycursor.execute("delete from fe_subject where id=%s",(did,))
        mydb.commit()
        msg="del"

    return render_template('edit_subject.html',msg=msg,data=dt)

@app.route('/add_subject',methods=['POST','GET'])
def add_subject():
    msg=""
    data=[]
    act=request.args.get("act")
    
    
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    if request.method=='POST':
        dept=request.form['dept']
        semester=request.form['semester']
        scode=request.form['scode']
        subject=request.form['subject']
        exam_date=request.form['exam_date']

        d2=exam_date.split("-")
        d22=d2[2]+"-"+d2[1]+"-"+d2[0]
        mycursor.execute("SELECT max(id)+1 FROM fe_subject")
        maxid = mycursor.fetchone()[0]
        if maxid is None:
            maxid=1
        sql = "INSERT INTO fe_subject(id,dept,scode,subject,semester,exam_date) VALUES (%s, %s, %s, %s,%s,%s)"
        val = (maxid,dept,scode,subject,semester,exam_date)
        mycursor.execute(sql, val)
        mydb.commit()
        msg="success"

      

    return render_template('add_subject.html',msg=msg,value1=value1)

@app.route('/add_att',methods=['POST','GET'])
def add_att():
    msg=""
    act=request.args.get("act")
    mess=""
    email=""
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    mycursor.execute("SELECT distinct(year) FROM fe_register")
    value2 = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_register")
    data = mycursor.fetchall()
    
    if request.method=='POST':
        rdate=request.form['rdate']
        j=1
        for dd in data:
            regno=dd[13]
            mycursor.execute("SELECT count(*) FROM fe_attendance where rdate=%s && regno=%s",(rdate,regno))
            cnt = mycursor.fetchone()[0]
            if cnt==0:
                att=request.form['att'+str(j)]

                mycursor.execute("SELECT max(id)+1 FROM fe_attendance")
                maxid = mycursor.fetchone()[0]
                if maxid is None:
                    maxid=1
                sql = "INSERT INTO fe_attendance(id,regno,rdate,attendance) VALUES (%s, %s, %s, %s)"
                val = (maxid,regno,rdate,att)
                mycursor.execute(sql, val)
                mydb.commit()
            else:
                mycursor.execute("update fe_attendance set attendance=%s where rdate=%s && regno=%s",(att,rdate,regno))
                mydb.commit()
            j+=1
            
        return redirect(url_for('view_att')) 
     
    

        
    return render_template('add_att.html',msg=msg,act=act,data=data)

@app.route('/view_att',methods=['POST','GET'])
def view_att():
    msg=""
    uname=""
    st=""
    act=request.args.get("act")
    data=[]

    if 'username' in session:
        uname = session['username']
    
    cursor = mydb.cursor()
   
    
    if request.method=='POST':
        
        rdate=request.form['rdate']
        #rdd=rd.split('-')
        #rdate=rdd[2]+"-"+rdd[1]+"-"+rdd[0]
        cursor.execute('SELECT count(*) FROM fe_attendance where rdate=%s',(rdate,))
        cnt = cursor.fetchone()[0]

        if cnt>0:
            act="1"
            cursor.execute('SELECT * FROM fe_attendance a,fe_register r where a.rdate=%s && a.regno=r.regno',(rdate,))
            data = cursor.fetchall()

   
    return render_template('view_att.html',msg=msg,act=act,data=data,st=st)


@app.route('/add_dept',methods=['POST','GET'])
def add_dept():
    msg=""
    act=request.args.get("act")
    mess=""
    email=""
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    mycursor.execute("SELECT distinct(year) FROM fe_register")
    value2 = mycursor.fetchall()
    
    if request.method=='POST':
 
        dept=request.form['dept']
       


        mycursor.execute("SELECT count(*) FROM fe_department where department=%s",(dept, ))
        cnt = mycursor.fetchone()[0]
        if cnt==0:
            mycursor.execute("SELECT max(id)+1 FROM fe_department")
            maxid = mycursor.fetchone()[0]
            if maxid is None:
                maxid=1
            sql = "INSERT INTO fe_department(id,department) VALUES (%s, %s)"
            val = (maxid, dept)
            
            
            mycursor.execute(sql, val)
            mydb.commit()
            return redirect(url_for('add_dept')) 
           
        else:
            msg="fail"

    mycursor.execute("SELECT * FROM fe_department")
    data = mycursor.fetchall()

    if act=="del":
        did=request.args.get("did")
        mycursor.execute("delete from fe_department where id=%s",(did,))
        mydb.commit()
        msg="ok"

        
    return render_template('add_dept.html',msg=msg,act=act,data=data)

@app.route('/add_hall',methods=['POST','GET'])
def add_hall():
    msg=""
    act=request.args.get("act")
    mess=""
    email=""
    mycursor = mydb.cursor()
    

    
    if request.method=='POST':
 
        hall=request.form['hall']
        seats=request.form['seats']


        mycursor.execute("SELECT max(id)+1 FROM fe_hall")
        maxid = mycursor.fetchone()[0]
        if maxid is None:
            maxid=1
        sql = "INSERT INTO fe_hall(id,hall,seats) VALUES (%s, %s, %s)"
        val = (maxid, hall, seats)
        
        
        mycursor.execute(sql, val)
        mydb.commit()
        return redirect(url_for('add_hall')) 
           
 
    mycursor.execute("SELECT * FROM fe_hall")
    data = mycursor.fetchall()

    if act=="del":
        did=request.args.get("did")
        mycursor.execute("delete from fe_hall where id=%s",(did,))
        mydb.commit()
        msg="ok"

        
    return render_template('add_hall.html',msg=msg,act=act,data=data)

@app.route('/add_exam',methods=['POST','GET'])
def add_exam():
    msg=""
    act=request.args.get("act")
    mess=""
    email=""
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    
    if request.method=='POST':
 
        dept=request.form['dept']
        exam=request.form['exam']


        mycursor.execute("SELECT max(id)+1 FROM fe_exam")
        maxid = mycursor.fetchone()[0]
        if maxid is None:
            maxid=1
        sql = "INSERT INTO fe_exam(id,dept,exam) VALUES (%s, %s, %s)"
        val = (maxid, dept, exam)
        
        
        mycursor.execute(sql, val)
        mydb.commit()
        return redirect(url_for('add_exam')) 
           
 
    mycursor.execute("SELECT * FROM fe_exam")
    data = mycursor.fetchall()

    if act=="del":
        did=request.args.get("did")
        mycursor.execute("delete from fe_exam where id=%s",(did,))
        mydb.commit()
        msg="ok"

        
    return render_template('add_exam.html',msg=msg,act=act,data=data,value1=value1)

@app.route('/add_table', methods=['GET', 'POST'])
def add_table():
    act=request.args.get("act")
    msg=""
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_staff where stype='Invigilator'")
    sdat = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_department")
    mdat = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_hall")
    hdat = mycursor.fetchall()

    exam=""
    mycursor.execute("SELECT * FROM fe_exam order by id desc")
    edat = mycursor.fetchall()
    for edat1 in edat:
        exam=edat1[2]
    
    if request.method=='POST':
        dept=request.form['dept']
        staff=request.form['staff']
        hall=request.form['hall']
        scode=request.form['scode']
        subject=request.form['subject']
        
        exam_time=request.form['exam_time']
        edate=request.form['edate']
        ed=edate.split("-")
        edate1=ed[2]+"-"+ed[1]+"-"+ed[0]
        
        mycursor.execute("SELECT max(id)+1 FROM fe_timetable")
        maxid = mycursor.fetchone()[0]
        if maxid is None:
            maxid=1
        sql = "INSERT INTO fe_timetable(id,dept,hall,staff,scode,subject,exam_time,edate,exam) VALUES (%s, %s, %s, %s, %s, %s, %s, %s,%s)"
        val = (maxid, dept, hall, staff, scode, subject, exam_time, edate1,exam)
        
        
        mycursor.execute(sql, val)
        mydb.commit()
        ####
        i=1
        mycursor.execute("SELECT * FROM fe_register where dept=%s",(dept,))
        fdat = mycursor.fetchall()
        for fdat1 in fdat:
            mycursor.execute("update fe_register set hall=%s,seat=%s where regno=%s",(hall,i,fdat1[13]))
            mydb.commit()
            i+=2
        
        msg="success"

    mycursor.execute("SELECT * FROM fe_timetable")
    data = mycursor.fetchall()

    if act=="del":
        did=request.args.get("did")
        mycursor.execute("delete from fe_timetable where id=%s",(did,))
        mydb.commit()
        msg="ok"

            
    return render_template('add_table.html',msg=msg,act=act,sdat=sdat,mdat=mdat,hdat=hdat,data=data)

@app.route('/hod_home',methods=['POST','GET'])
def hod_home():
    data=[]
    act=request.args.get("act")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_register")
    data = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    mycursor.execute("SELECT distinct(year) FROM fe_register")
    value2 = mycursor.fetchall()

    if request.method=='POST':
        dept=request.form['dept']
        year=request.form['year']
        if dept!="" and year!="":
            mycursor.execute("SELECT * FROM fe_register where dept=%s && year=%s",(dept,year))
            data = mycursor.fetchall()
    else:
        mycursor.execute("SELECT * FROM fe_register")
        data = mycursor.fetchall()

   
        
    return render_template('hod_home.html',data=data,value1=value1,value2=value2)

@app.route('/staff_home',methods=['POST','GET'])
def staff_home():
    data=[]
    act=request.args.get("act")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_register")
    data = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_department")
    value1 = mycursor.fetchall()

    mycursor.execute("SELECT distinct(year) FROM fe_register")
    value2 = mycursor.fetchall()

    ############
    now = datetime.datetime.now()
    rdate=now.strftime("%d-%m-%Y")
    
    mycursor.execute('SELECT count(*) FROM fe_attendance where rdate=%s',(rdate,))
    cnt = mycursor.fetchone()[0]

    if cnt==0:
        
        mycursor.execute('SELECT * FROM fe_register')
        drow = mycursor.fetchall()

        for rw in drow:
            regno=rw[13]
            mycursor.execute("SELECT max(id)+1 FROM fe_attendance")
            maxid = mycursor.fetchone()[0]
            if maxid is None:
                maxid=1
            
            sql = "INSERT INTO fe_attendance(id, regno, rdate, attendance, mask_st) VALUES (%s, %s, %s, %s, %s)"
            val = (maxid, regno, rdate, 'Absent', '-')
            print(sql)
            mycursor.execute(sql, val)
            mydb.commit()
    ############

    if request.method=='POST':
        dept=request.form['dept']
        year=request.form['year']
        if dept!="" and year!="":
            mycursor.execute("SELECT * FROM fe_register where dept=%s && year=%s",(dept,year))
            data = mycursor.fetchall()
    else:
        mycursor.execute("SELECT * FROM fe_register")
        data = mycursor.fetchall()

   
        
    return render_template('staff_home.html',data=data,value1=value1,value2=value2)


@app.route('/staff_verify',methods=['POST','GET'])
def staff_verify():
    data=[]
    data2=[]
    s1=""
    regno=""
    vid=""
    act=request.args.get("act")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_register")
    data = mycursor.fetchall()


    ############
    now = datetime.datetime.now()
    rdate=now.strftime("%d-%m-%Y")
    
    ff=open("static/sms.txt","w")
    ff.write("1")
    ff.close()
    ############

    if request.method=='POST':
        regno=request.form['regno']
        
        mycursor.execute("SELECT count(*) FROM fe_register where regno=%s",(regno,))
        cnt = mycursor.fetchone()[0]
        if cnt>0:
            s1="1"
            mycursor.execute("SELECT * FROM fe_register where regno=%s",(regno,))
            data = mycursor.fetchone()
            dept=data[6]
            vid=str(data[0])

            mycursor.execute("SELECT count(*) FROM fe_timetable where dept=%s && edate=%s",(dept,rdate))
            dd = mycursor.fetchone()[0]

            if dd>0:
                mycursor.execute("SELECT * FROM fe_timetable where dept=%s && edate=%s limit 0,1",(dept,rdate))
                data2 = mycursor.fetchall()
            else:

                s1="3"
            
        
        else:
            s1="2"

   
        
    return render_template('staff_verify.html',s1=s1,regno=regno,data=data,data2=data2,vid=vid)




@app.route('/view_report',methods=['POST','GET'])
def view_report():
    msg=""
    uname=""
    act=request.args.get("act")
    data=[]

    if 'username' in session:
        uname = session['username']

    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_staff where uname=%s",(uname,))
    data1 = mycursor.fetchone()
    dept=data1[9]

    mycursor.execute("SELECT * FROM fe_detect where dept=%s order by id desc",(dept,))
    data = mycursor.fetchall()



        
    return render_template('view_report.html',data=data)

@app.route('/view_staff', methods=['GET', 'POST'])
def view_staff():
    #import student
    msg=""
    act=request.args.get("act")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_staff")
    data = mycursor.fetchall()

    if act=="del":
        did=request.args.get("did")
        mycursor.execute("delete from fe_staff where id=%s",(did,))
        mydb.commit()
        msg="ok"

    return render_template('view_staff.html',msg=msg,data=data)

@app.route('/view_table', methods=['GET', 'POST'])
def view_table():
    #import student
    msg=""
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_timetable")
    data = mycursor.fetchall()

    return render_template('view_table.html',msg=msg,data=data)


def getImagesAndLabels(path):

    
    detector = cv2.CascadeClassifier("haarcascade_frontalface_default.xml");

    imagePaths = [os.path.join(path,f) for f in os.listdir(path)]     
    faceSamples=[]
    ids = []

    for imagePath in imagePaths:

        PIL_img = Image.open(imagePath).convert('L') # convert it to grayscale
        img_numpy = np.array(PIL_img,'uint8')

        id = int(os.path.split(imagePath)[-1].split(".")[1])
        faces = detector.detectMultiScale(img_numpy)

        for (x,y,w,h) in faces:
            faceSamples.append(img_numpy[y:y+h,x:x+w])
            ids.append(id)

    return faceSamples,ids


@app.route('/add_photo',methods=['POST','GET'])
def add_photo():
    vid = request.args.get('vid')
    ff1=open("photo.txt","w")
    ff1.write("2")
    ff1.close()

    #ff2=open("mask.txt","w")
    #ff2.write("face")
    #ff2.close()
    act = request.args.get('act')

    cursor = mydb.cursor()
    
    cursor.execute("SELECT * FROM fe_register where id=%s",(vid,))
    value = cursor.fetchone()
    name=value[1]
    sid=value[13]
    
    ff=open("user.txt","w")
    ff.write(name)
    ff.close()

    ff=open("user1.txt","w")
    ff.write(vid)
    ff.close()
    

    
    
    if request.method=='POST':
        vid=request.form['vid']
        fimg="v"+vid+".jpg"
        

        cursor.execute('delete from fe_face WHERE vid = %s', (vid, ))
        mydb.commit()

        

        ff=open("det.txt","r")
        v=ff.read()
        ff.close()
        vv=int(v)
        v1=vv-1
        #vface1="User."+vid+"."+str(v1)+".jpg"
        vface1=sid+".jpg"
        i=2
        while i<vv:
            
            cursor.execute("SELECT max(id)+1 FROM fe_face")
            maxid = cursor.fetchone()[0]
            if maxid is None:
                maxid=1
            vface="User."+vid+"."+str(i)+".jpg"
            sql = "INSERT INTO fe_face(id, vid, vface) VALUES (%s, %s, %s)"
            val = (maxid, vid, vface)
            print(val)
            cursor.execute(sql,val)
            mydb.commit()
            i+=1

        
            
        cursor.execute('update fe_register set fimg=%s WHERE id = %s', (vface1, vid))
        mydb.commit()
        shutil.copy('static/faces/f1.jpg', 'static/photo/'+vface1)

        
        ##########
        
        ##Training face
        # Path for face image database
        path = 'dataset'

        recognizer = cv2.face.LBPHFaceRecognizer_create()

        # function to get the images and label data
        

        print ("\n [INFO] Training faces. It will take a few seconds. Wait ...")
        faces,ids = getImagesAndLabels(path)
        recognizer.train(faces, np.array(ids))

        # Save the model into trainer/trainer.yml
        recognizer.write('trainer/trainer.yml') # recognizer.save() worked on Mac, but not on Pi

        # Print the numer of faces trained and end program
        print("\n [INFO] {0} faces trained. Exiting Program".format(len(np.unique(ids))))






        #################################################
        cursor = mydb.cursor()
        cursor.execute("SELECT * FROM fe_face where vid=%s",(vid, ))
        dt = cursor.fetchall()
        for rs in dt:
            ##Preprocess
            path="static/frame/"+rs[2]
            path2="static/process1/"+rs[2]
            mm2 = PIL.Image.open(path).convert('L')
            rz = mm2.resize((200,200), PIL.Image.ANTIALIAS)
            rz.save(path2)
            
            '''img = cv2.imread(path2) 
            dst = cv2.fastNlMeansDenoisingColored(img, None, 10, 10, 7, 15)
            path3="static/process2/"+rs[2]
            cv2.imwrite(path3, dst)'''
            #noice
            img = cv2.imread('static/process1/'+rs[2]) 
            dst = cv2.fastNlMeansDenoisingColored(img, None, 10, 10, 7, 15)
            fname2='ns_'+rs[2]
            cv2.imwrite("static/process1/"+fname2, dst)
            ######
            ##bin
            image = cv2.imread('static/process1/'+rs[2])
            original = image.copy()
            kmeans = kmeans_color_quantization(image, clusters=4)

            # Convert to grayscale, Gaussian blur, adaptive threshold
            gray = cv2.cvtColor(kmeans, cv2.COLOR_BGR2GRAY)
            blur = cv2.GaussianBlur(gray, (3,3), 0)
            thresh = cv2.adaptiveThreshold(blur,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV,21,2)
            
            # Draw largest enclosing circle onto a mask
            mask = np.zeros(original.shape[:2], dtype=np.uint8)
            cnts = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cnts = cnts[0] if len(cnts) == 2 else cnts[1]
            cnts = sorted(cnts, key=cv2.contourArea, reverse=True)
            for c in cnts:
                ((x, y), r) = cv2.minEnclosingCircle(c)
                cv2.circle(image, (int(x), int(y)), int(r), (36, 255, 12), 2)
                cv2.circle(mask, (int(x), int(y)), int(r), 255, -1)
                break
            
            # Bitwise-and for result
            result = cv2.bitwise_and(original, original, mask=mask)
            result[mask==0] = (0,0,0)

            
            ###cv2.imshow('thresh', thresh)
            ###cv2.imshow('result', result)
            ###cv2.imshow('mask', mask)
            ###cv2.imshow('kmeans', kmeans)
            ###cv2.imshow('image', image)
            ###cv2.waitKey()

            cv2.imwrite("static/process1/bin_"+rs[2], thresh)
            

            ###RPN - Segment
            img = cv2.imread('static/process1/'+rs[2])
            gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
            ret, thresh = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)

            
            kernel = np.ones((3,3),np.uint8)
            opening = cv2.morphologyEx(thresh,cv2.MORPH_OPEN,kernel, iterations = 2)

            # sure background area
            sure_bg = cv2.dilate(opening,kernel,iterations=3)

            # Finding sure foreground area
            dist_transform = cv2.distanceTransform(opening,cv2.DIST_L2,5)
            ret, sure_fg = cv2.threshold(dist_transform,0.7*dist_transform.max(),255,0)

            # Finding unknown region
            sure_fg = np.uint8(sure_fg)
            segment = cv2.subtract(sure_bg,sure_fg)
            img = Image.fromarray(img)
            segment = Image.fromarray(segment)
            path3="static/process2/fg_"+rs[2]
            segment.save(path3)
            ####
            img = cv2.imread('static/process2/fg_'+rs[2])
            gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
            ret, thresh = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)

            
            kernel = np.ones((3,3),np.uint8)
            opening = cv2.morphologyEx(thresh,cv2.MORPH_OPEN,kernel, iterations = 2)

            # sure background area
            sure_bg = cv2.dilate(opening,kernel,iterations=3)

            # Finding sure foreground area
            dist_transform = cv2.distanceTransform(opening,cv2.DIST_L2,5)
            ret, sure_fg = cv2.threshold(dist_transform,0.7*dist_transform.max(),255,0)

            # Finding unknown region
            sure_fg = np.uint8(sure_fg)
            segment = cv2.subtract(sure_bg,sure_fg)
            img = Image.fromarray(img)
            segment = Image.fromarray(segment)
            path3="static/process2/fg_"+rs[2]
            segment.save(path3)
            '''
            img = cv2.imread(path2)
            gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
            ret, thresh = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)

            # noise removal
            kernel = np.ones((3,3),np.uint8)
            opening = cv2.morphologyEx(thresh,cv2.MORPH_OPEN,kernel, iterations = 2)

            # sure background area
            sure_bg = cv2.dilate(opening,kernel,iterations=3)

            # Finding sure foreground area
            dist_transform = cv2.distanceTransform(opening,cv2.DIST_L2,5)
            ret, sure_fg = cv2.threshold(dist_transform,0.7*dist_transform.max(),255,0)

            # Finding unknown region
            sure_fg = np.uint8(sure_fg)
            segment = cv2.subtract(sure_bg,sure_fg)
            img = Image.fromarray(img)
            segment = Image.fromarray(segment)
            path3="static/process2/"+rs[2]
            segment.save(path3)
            '''
            #####
            image = cv2.imread(path2)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            edged = cv2.Canny(gray, 50, 100)
            image = Image.fromarray(image)
            edged = Image.fromarray(edged)
            path4="static/process3/"+rs[2]
            edged.save(path4)
            ##
        ###
        cursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
        cnt = cursor.fetchone()[0]
        
        return redirect(url_for('view_photo',vid=vid,act='success'))
        
    
    cursor.execute("SELECT * FROM fe_register")
    data = cursor.fetchall()
    return render_template('add_photo.html',data=data, vid=vid)

def kmeans_color_quantization(image, clusters=8, rounds=1):
    h, w = image.shape[:2]
    samples = np.zeros([h*w,3], dtype=np.float32)
    count = 0

    for x in range(h):
        for y in range(w):
            samples[count] = image[x][y]
            count += 1

    compactness, labels, centers = cv2.kmeans(samples,
            clusters, 
            None,
            (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10000, 0.0001), 
            rounds, 
            cv2.KMEANS_RANDOM_CENTERS)

    centers = np.uint8(centers)
    res = centers[labels.flatten()]
    return res.reshape((image.shape))

@app.route('/view_photo',methods=['POST','GET'])
def view_photo():
    ff1=open("photo.txt","w")
    ff1.write("1")
    ff1.close()
    vid=""
    value=[]
    if request.method=='GET':
        vid = request.args.get('vid')
        mycursor = mydb.cursor()
        mycursor.execute("SELECT * FROM fe_face where vid=%s",(vid, ))
        value = mycursor.fetchall()

    if request.method=='POST':
        print("Training")
        vid=request.form['vid']
        
        #shutil.copy('static/img/11.png', 'static/process4/'+rs[2])
       
        #return redirect(url_for('view_photo1',vid=vid))
        
    return render_template('view_photo.html', result=value,vid=vid)



@app.route('/pro1',methods=['POST','GET'])
def pro1():
    s1=""
    vid = request.args.get('vid')
    act = request.args.get('act')
    value=[]
    
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
    cnt = mycursor.fetchone()[0]

    if act is None:
        act=1
        
    act1=int(act)-1
    act2=int(act)+1
    act3=str(act2)
    
    n=10
    if act1<n:
        s1="1"
        mycursor.execute("SELECT * FROM fe_face where vid=%s limit %s,1",(vid, act1))
        value = mycursor.fetchone()
    else:
        s1="2"

    
    return render_template('pro1.html', value=value,vid=vid, act=act3,s1=s1)

@app.route('/pro2',methods=['POST','GET'])
def pro2():
    s1=""
    vid = request.args.get('vid')
    act = request.args.get('act')
    value=[]
    
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
    cnt = mycursor.fetchone()[0]

    if act is None or act=='0':
        act=1
        
    act1=int(act)-1
    act2=int(act)+1
    act3=str(act2)
    
    n=10
    if act1<n:
        s1="1"
        mycursor.execute("SELECT * FROM fe_face where vid=%s limit %s,1",(vid, act1))
        value = mycursor.fetchone()
    else:
        s1="2"

    
    return render_template('pro2.html', value=value,vid=vid, act=act3,s1=s1)

@app.route('/pro3',methods=['POST','GET'])
def pro3():
    s1=""
    vid = request.args.get('vid')
    act = request.args.get('act')
    value=[]
    
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
    cnt = mycursor.fetchone()[0]

    if act is None:
        act=1
        
    act1=int(act)-1
    act2=int(act)+1
    act3=str(act2)
    
    n=10
    if act1<n:
        s1="1"
        mycursor.execute("SELECT * FROM fe_face where vid=%s limit %s,1",(vid, act1))
        value = mycursor.fetchone()
    else:
        s1="2"

    
    return render_template('pro3.html', value=value,vid=vid, act=act3,s1=s1)

@app.route('/pro4',methods=['POST','GET'])
def pro4():
    s1=""
    vid = request.args.get('vid')
    act = request.args.get('act')
    value=[]
    
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
    cnt = mycursor.fetchone()[0]

    if act is None:
        act=1
        
    act1=int(act)-1
    act2=int(act)+1
    act3=str(act2)
    
    n=10
    if act1<n:
        s1="1"
        mycursor.execute("SELECT * FROM fe_face where vid=%s limit %s,1",(vid, act1))
        value = mycursor.fetchone()
    else:
        s1="2"

    
    return render_template('pro4.html', value=value,vid=vid, act=act3,s1=s1)

@app.route('/pro5',methods=['POST','GET'])
def pro5():
    s1=""
    vid = request.args.get('vid')
    act = request.args.get('act')
    value=[]
    
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
    cnt = mycursor.fetchone()[0]

    if act is None:
        act=1
        
    act1=int(act)-1
    act2=int(act)+1
    act3=str(act2)
    
    n=10
    if act1<n:
        s1="1"
        mycursor.execute("SELECT * FROM fe_face where vid=%s limit %s,1",(vid, act1))
        value = mycursor.fetchone()
    else:
        s1="2"

    
    return render_template('pro5.html', value=value,vid=vid, act=act3,s1=s1)

@app.route('/pro6',methods=['POST','GET'])
def pro6():
    s1=""
    vid = request.args.get('vid')
    act = request.args.get('act')
    value=[]
    
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
    cnt = mycursor.fetchone()[0]

    if act is None:
        act=1
        
    act1=int(act)-1
    act2=int(act)+1
    act3=str(act2)
    
    n=10
    if act1<n:
        s1="1"
        mycursor.execute("SELECT * FROM fe_face where vid=%s limit %s,1",(vid, act1))
        value = mycursor.fetchone()
    else:
        s1="2"

    
    return render_template('pro6.html', value=value,vid=vid, act=act3,s1=s1)

@app.route('/pro7',methods=['POST','GET'])
def pro7():
    s1=""
    vid = request.args.get('vid')
    act = request.args.get('act')
    value=[]
    
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT count(*) FROM fe_face where vid=%s",(vid, ))
    cnt = mycursor.fetchone()[0]

    if act is None:
        act=1
        
    act1=int(act)-1
    act2=int(act)+1
    act3=str(act2)
    
    n=10
    if act1<n:
        s1="1"
        mycursor.execute("SELECT * FROM fe_face where vid=%s limit %s,1",(vid, act1))
        value = mycursor.fetchone()
    else:
        s1="2"

    
    return render_template('pro7.html', value=value,vid=vid, act=act3,s1=s1)

@app.route('/monitor', methods=['GET', 'POST'])
def monitor():
    
    cam1=request.args.get("cam1")
    cam2=request.args.get("cam2")
    cam3=request.args.get("cam3")
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM admin")
    value = mycursor.fetchone()

    ff=open("static/sms.txt","w")
    ff.write("1")
    ff.close()

    
    now = datetime.datetime.now()
    rdate=now.strftime("%d-%m-%Y")
        
    mycursor.execute('SELECT count(*) FROM fe_attendance where rdate=%s',(rdate,))
    cnt = mycursor.fetchone()[0]

    if cnt==0:
        
        mycursor.execute('SELECT * FROM register')
        drow = mycursor.fetchall()

        for rw in drow:
            regno=rw[13]
            mycursor.execute("SELECT max(id)+1 FROM fe_attendance")
            maxid = mycursor.fetchone()[0]
            if maxid is None:
                maxid=1
            
            sql = "INSERT INTO fe_attendance(id, regno, rdate, attendance, mask_st) VALUES (%s, %s, %s, %s, %s)"
            val = (maxid, regno, rdate, 'Absent', '-')
            print(sql)
            mycursor.execute(sql, val)
            mydb.commit()
            

    return render_template('monitor.html',cam1=cam1,cam2=cam2,cam3=cam3,value=value)

@app.route('/staff_verify2',methods=['POST','GET'])
def staff_verify2():
    data=[]
    data2=[]
    s1=""
    regno=request.args.get("regno")
    vid=request.args.get("vid")
    act=request.args.get("act")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_register")
    data = mycursor.fetchall()


    ############
    now = datetime.datetime.now()
    rdate=now.strftime("%d-%m-%Y")
    
   
    ############

  
   
        
    return render_template('staff_verify2.html',s1=s1,regno=regno,vid=vid)

@app.route('/process1', methods=['GET', 'POST'])
def process1():
    s1=""
    regno=request.args.get("regno")
    vid=request.args.get("vid")

    ff=open("static/cam1.txt","w")
    ff.write("")
    ff.close()
   

    return render_template('process1.html',regno=regno,vid=vid)

@app.route('/process11', methods=['GET', 'POST'])
def process11():
    st=""
    sms=""
    data=[]
    data2=[]
    mess=""
    mobile=""
    regno=request.args.get("regno")
    vid=request.args.get("vid")

    mycursor = mydb.cursor()

    ff=open("static/sms.txt","r")
    ss=ff.read()
    ff.close()

    now = datetime.datetime.now()
    rdate=now.strftime("%d-%m-%Y")

    ff=open("static/cam1.txt","r")
    uid=ff.read()
    ff.close()

    mycursor.execute("SELECT * FROM fe_register where id=%s",(vid,))
    data = mycursor.fetchone()
    name=data[1]
    dept=data[6]

    mycursor.execute("SELECT * FROM fe_staff where dept=%s && stype='HOD'",(dept,))
    data4 = mycursor.fetchone()
    mobile=data4[2]

    

    if vid==uid:
        st="1"

        

        mycursor.execute("SELECT * FROM fe_timetable where dept=%s && edate=%s",(dept,rdate))
        data2 = mycursor.fetchall()

        mycursor.execute("update fe_attendance set attendance='Present' where regno=%s && rdate=%s",(regno,rdate))
        mydb.commit()
    else:
        st="2"
        
        ss1=int(ss)+1
        if ss1<=3:
            sms="1"
            ff=open("static/sms.txt","w")
            ff.write(str(ss1))
            ff.close()
        mycursor.execute("SELECT max(id)+1 FROM fe_detect")
        maxid = mycursor.fetchone()[0]
        if maxid is None:
            maxid=1

        fn="d"+str(maxid)+".jpg"
        shutil.copy("static/faces/f1.jpg","static/detect/"+fn)

        mess="RegNo.:"+regno+", Impersonation Student"
        
        sql = "INSERT INTO fe_detect(id, regno,name, face_img, dept) VALUES (%s, %s, %s, %s, %s)"
        val = (maxid,regno,name,fn,dept)
        
        mycursor.execute(sql, val)
        mydb.commit()
    
    
    return render_template('process11.html',regno=regno,vid=vid,st=st,data=data,data2=data2,sms=sms,mobile=mobile,mess=mess)

@app.route('/verify_cam', methods=['GET', 'POST'])
def verify_cam():
    s1=""
    

    return render_template('verify_cam.html')

@app.route('/process2', methods=['GET', 'POST'])
def process2():
    s1=""
    
    ff=open("static/cam1.txt","w")
    ff.write("")
    ff.close()
   

    return render_template('process2.html')

@app.route('/process22', methods=['GET', 'POST'])
def process22():
    st=""
    data=[]
    data2=[]
    f_st=""
    a_st=""
    per=0
    msg=""

    mycursor = mydb.cursor()

    now = datetime.datetime.now()
    rdate=now.strftime("%d-%m-%Y")

    ff=open("static/cam1.txt","r")
    uid=ff.read()
    ff.close()

    

    if uid=="":
        st="2"
    else:
        mycursor.execute("SELECT count(*) FROM fe_register where id=%s",(uid,))
        cnt = mycursor.fetchone()[0]
        if cnt>0:
            st="1"
            
            mycursor.execute("SELECT * FROM fe_register where id=%s",(uid,))
            data = mycursor.fetchone()
            name=data[1]
            dept=data[6]

        #mycursor.execute("SELECT * FROM fe_timetable where dept=%s && edate=%s",(dept,rdate))
        #data2 = mycursor.fetchall()
        

   
    
    return render_template('process22.html',msg=msg,st=st,data=data,data2=data2)



@app.route('/verify_st', methods=['GET', 'POST'])
def verify_st():
    msg=""
    f_st=""
    a_st=""
    per=0
    bal=0
    data=[]
    exam=""
    hall=""
    seat=""
    
    sid=request.args.get("sid")
    mycursor = mydb.cursor()

    mycursor.execute("SELECT * FROM fe_admin")
    cdd = mycursor.fetchone()
    college=cdd[2]

    seat1=0
    mycursor.execute("SELECT * FROM fe_register")
    sd = mycursor.fetchall()
    j=1
    for sd1 in sd:
        if sd1[13]==sid:
            seat1=j
            break
        j+=1
    seat=str(seat1)
        
    mycursor.execute("SELECT * FROM fe_register where regno=%s",(sid,))
    data = mycursor.fetchone()
    name=data[1]
    dept=data[6]
    year=data[7]
    email=data[4]
        
    tot=data[18]
    paid=data[19]
    bal=tot-paid

    mycursor.execute("SELECT * FROM fe_exam where dept=%s",(dept,))
    edd = mycursor.fetchall()
    for ed in edd:
        exam=ed[2]

    sbb=[]
    mycursor.execute("SELECT * FROM fe_subject where dept=%s limit 0,5",(dept,))
    sjj = mycursor.fetchall()
    for sj in sjj:
        sb=[]
        sb.append(sj[2])
        sb.append(sj[3])
        sb.append(sj[6])
        sb.append("10:00 AM - 1:00 PM")
        sbb.append(sb)

    mycursor.execute("SELECT * FROM fe_hall")
    edd1 = mycursor.fetchall()
    for ed1 in edd1:
        hall=ed1[1]
        
    if tot==paid:
        
        f_st="1"

    mycursor.execute("SELECT count(*) FROM fe_attendance where regno=%s",(data[13],))
    cnt = mycursor.fetchone()[0]
    if cnt>0:
        mycursor.execute("SELECT count(*) FROM fe_attendance where attendance='Present' and regno=%s",(data[13],))
        pcnt = mycursor.fetchone()[0]

        per=(pcnt/cnt)*100

        if per>=75:
            a_st="1"

    if f_st=="1":
        if a_st=="1":


            
            ###Generate Hallticket
            # Load the image
            image = Image.open("static/images/hallticket.jpg")

            # Create a drawing object
            draw = ImageDraw.Draw(image)

            # Define text and font with size
            font_size = 40 # Change this value to adjust font size
            font = ImageFont.truetype("arial.ttf", font_size)

            font_size2 = 22 # Change this value to adjust font size
            font2 = ImageFont.truetype("arial.ttf", font_size2)

            font_size21 = 18 # Change this value to adjust font size
            font21 = ImageFont.truetype("arial.ttf", font_size21)
            
            font_size3 = 30 # Change this value to adjust font size
            font3 = ImageFont.truetype("arial.ttf", font_size3)

            font_size4 = 40 # Change this value to adjust font size
            font4 = ImageFont.truetype("arial.ttf", font_size4)
            # Define text and position
            text = college
            position = (240,35) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font4)

            text = name
            position = (308,190) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sid
            position = (308,218) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = dept
            position = (308,246) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = year
            position = (308,274) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = exam
            position = (530,100) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font2)

            text = hall
            position = (155,650) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font2)

            text = seat
            position = (382,650) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font2)

            #---1
            text = sbb[0][0]
            position = (84,440) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[0][1]
            position = (284,440) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[0][2]
            position = (526,440) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[0][3]
            position = (703,440) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            #---2
            text = sbb[1][0]
            position = (84,480) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[1][1]
            position = (284,480) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[1][2]
            position = (526,480) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[1][3]
            position = (703,480) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            #---3
            text = sbb[2][0]
            position = (84,520) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[2][1]
            position = (284,520) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[2][2]
            position = (526,520) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[2][3]
            position = (703,520) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            #---4
            text = sbb[3][0]
            position = (84,560) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[3][1]
            position = (284,560) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[3][2]
            position = (526,560) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[3][3]
            position = (703,560) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            #---5
            text = sbb[4][0]
            position = (84,600) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[4][1]
            position = (284,600) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[4][2]
            position = (526,600) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            text = sbb[4][3]
            position = (703,600) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font21)

            

            '''text = cert_id
            position = (378,895) 
            text_color = (0, 0, 0)  # color
            draw.text(position, text, fill=text_color, font=font3)'''

            # Save and show the image
            fnn=sid+".jpg"
            image.save("static/upload/"+fnn)
            ###
            ##
            background = Image.open("static/upload/"+sid+".jpg")
            overlay = Image.open("static/photo/"+sid+".jpg")

            # Resize the overlay if necessary
            overlay = overlay.resize((100, 100)) # Example: resize to 100x100

            # Ensure the overlay is in RGBA format to handle transparency
            overlay = overlay.convert("RGBA")

            # Create a copy of the background to paste the overlay onto
            background_copy = background.copy()

            # Calculate the position to paste the overlay (e.g., center)
            position = (54,188)

            # Paste the overlay onto the background
            background_copy.paste(overlay, position, overlay)

            # Save the result
            fnn=sid+".jpg"
            background_copy.save("static/upload/"+fnn)
            ######
            image = Image.open("static/upload/"+fnn)

            # Convert to RGB if it's not (PDF requires RGB)
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Save as PDF
            image.save("static/upload/"+sid+".pdf")

            print(email)
            ##send mail
            fnn2=sid+".pdf"
            mess="Dear "+name+", Reg. No.:"+sid+" Your Hall Ticket attached here"
            with app.app_context():
                msg = Message(subject="Hall Ticket", sender=app.config.get("MAIL_USERNAME"),recipients=[email], body=mess)
                with app.open_resource("static/upload/"+fnn2) as fp:  
                    msg.attach("static/upload/"+fnn2, "application/pdf", fp.read())
                mail.send(msg)
            ####

            ###
            msg="yes"

            
    
        else:
            msg="no_att"
    else:
        msg="no_fees"

    return render_template('verify_st.html',msg=msg,data=data,bal=bal,att=per,sid=sid)

@app.route('/test2', methods=['GET', 'POST'])
def test2():
    msg=""
    f_st=""
    a_st=""
    per=0
    bal=0
    data=[]
    sdata=[]
    exam=""
    college=""
    seat=0
    hall=""
    
    sid=request.args.get("sid")
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM fe_register where regno=%s",(sid,))
    data = mycursor.fetchone()
    name=data[1]
    dept=data[6]

    mycursor.execute("SELECT * FROM fe_register")
    sd = mycursor.fetchall()
    j=1
    for sd1 in sd:
        if sd1[13]==sid:
            seat=j
            break
        j+=1
            

    mycursor.execute("SELECT * FROM fe_subject where dept=%s",(dept,))
    sdata = mycursor.fetchall()

    mycursor.execute("SELECT * FROM fe_exam where dept=%s",(dept,))
    edd = mycursor.fetchall()
    for ed in edd:
        exam=ed[2]

    mycursor.execute("SELECT * FROM fe_hall")
    edd1 = mycursor.fetchall()
    for ed1 in edd1:
        hall=ed1[1]

    mycursor.execute("SELECT * FROM fe_admin where username='admin'")
    cdd = mycursor.fetchone()
    college=cdd[2]
    
   
    return render_template('test2.html',msg=msg,data=data,bal=bal,att=per,sdata=sdata,exam=exam,college=college,sid=sid,seat=seat,hall=hall)


@app.route('/logout')
def logout():
    # remove the username from the session if it is there
    #session.pop('username', None)
    return redirect(url_for('index'))



#######
def gen2(camera):
    while True:
        frame = camera.get_frame()
    

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')
@app.route('/video_feed2')
def video_feed2():

    return Response(gen2(VideoCamera2()),
                    mimetype='multipart/x-mixed-replace; boundary=frame')
##########
def gen(camera):

    while True:
        frame = camera.get_frame()
    

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')

    
@app.route('/video_feed')
def video_feed():
    
    return Response(gen(VideoCamera()),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

#########
if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)
