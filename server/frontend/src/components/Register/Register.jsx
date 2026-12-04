import React, {useState} from 'react';
import {useNavigate} from 'react-router-dom';
export default function Register(){
 const [data,setData]=useState({userName:'',firstName:'',lastName:'',email:'',password:''});
 const [error,setError]=useState(''); const navigate=useNavigate();
 const fields=[['userName','Username','text'],['firstName','First Name','text'],['lastName','Last Name','text'],['email','Email','email'],['password','Password','password']];
 async function register(e){e.preventDefault();const r=await fetch('/djangoapp/register',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(r.ok){sessionStorage.setItem('username',j.userName);navigate('/dealers');}else setError(j.status);}
 return <main className="container py-4"><h1>Sign-up</h1><form onSubmit={register} style={{maxWidth:480}}>{fields.map(([key,label,type])=><label className="form-label d-block mb-3" key={key}>{label}<input className="form-control" name={key} type={type} required value={data[key]} onChange={e=>setData({...data,[key]:e.target.value})}/></label>)}<button className="btn btn-primary" type="submit">Register</button><p role="alert">{error}</p></form></main>;
}
