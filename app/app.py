from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Depends
from app.schemas import PostCreate, PostResponse, UserRead, UserCreate, UserUpdate
from app.db import Post, create_db_and_tables, get_async_session, User
from sqlalchemy.ext.asyncio import AsyncSession  # as soon as applivation starts, it creates the database and tables
from contextlib import asynccontextmanager
from sqlalchemy import select
from app.images import imagekit

import shutil 
import os
import uuid
import tempfile 
from app.users import current_active_user, auth_backend, fastapi_users

@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()         #2, then it will create the database and tables
    yield

app = FastAPI(lifespan=lifespan)   #1, here lifespan is gonna automatically call above lifespan function as soon as the application starts 

app.include_router(fastapi_users.get_auth_router(auth_backend), prefix="/auth/jwt", tags=["auth"])
app.include_router(fastapi_users.get_register_router(UserRead, UserCreate), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_reset_password_router(), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_verify_router(UserRead), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_users_router(UserRead, UserUpdate), prefix="/users", tags=["users"])

@app.post("/upload")
async  def upload_file(                    #we are using async def because we are going to have some async operations inside this function where we wait for something to occur
        file: UploadFile = File(...),      #we will receive a file object 
        caption: str = Form(""),         #rather than excepting request body we are going to accept request form 
        user: UserRead = Depends(current_active_user),   #we are going to get the current active user using dependency injection
        session: AsyncSession = Depends(get_async_session)   #dependency injection #we are going to get an async session from the get_async_session function
):
    temp_file_path = None
    
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            temp_file_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)   #we copy the contents of the uploaded file to the temporary file

        # Open the temp file and ensure it's closed before we attempt to delete it
        f = open(temp_file_path, "rb")
        try:
            upload_result = imagekit.files.upload(
                file=f,
                file_name=file.filename,
                use_unique_file_name=True,
                tags=["backend-upload"],
            )
        finally:
            try:
                f.close()
            except Exception:
                pass

        # imagekit.files.upload returns a FileUploadResponse model on success.
        if getattr(upload_result, "url", None):
            post = Post(
                user_id=user.id,
                caption=caption,
                url=upload_result.url,
                file_type="video" if file.content_type.startswith("video/") else "image",
                file_name=upload_result.name,
                file_id=upload_result.file_id,
            )
            session.add(post)        #we add the post object to the session
            await session.commit()   #we commit the session to save the post to the database
            await session.refresh(post)  #we refresh the post object to get the updated data from the database
            return post
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 
    
    finally: 
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        file.file.close()

@app.get("/feed")
async def get_feed(
    session: AsyncSession = Depends(get_async_session),
    user: UserRead = Depends(current_active_user)
):
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))   #we execute a select query to get all posts from the database
    posts = [row[0] for row in result.all()]   #we fetch all the results and extract the post objects from the rows
    
    result = await session.execute(select(User))
    users = [row[0] for row in result.all()]
    user_dict = {u.id: u.email for u in users}

    posts_data = []
    for post in posts:
        posts_data.append(
            {
                "id": str(post.id),
                "user_id": str(post.user_id),
                "caption": post.caption,
                "url": post.url,
                "file_type": post.file_type,
                "file_name": post.file_name,
                "created_at": post.created_at.isoformat(),
                "is_owner": post.user_id == user.id,
                "email": user_dict.get(post.user_id, "unknown")
            }
        )
    return {"posts": posts_data}

@app.delete("/posts/{post_id}")
async def delete_post(post_id: str, session: AsyncSession = Depends(get_async_session), user: UserRead = Depends(current_active_user)):
    try:
        post_uuid = uuid.UUID(post_id)
        result = await session.execute(select(Post).where(Post.id == post_uuid))
        post = result.scalars().first()

        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        if post.user_id != user.id: 
            raise HTTPException(status_code = 403, detail="You don't have permission to delete this post")

        # Attempt to delete the file from ImageKit if we have a stored file_id.
        if getattr(post, "file_id", None):
            try:
                # Delete remote file from ImageKit
                imagekit.files.delete(post.file_id)
            except Exception as e:
                raise HTTPException(status_code=502, detail=f"Failed to delete remote file: {e}")

            # Attempt to purge CDN/internal cache for the file URL so it disappears
            # from the delivery CDN quickly. This is best-effort: log or ignore
            # failures so local DB deletion can continue.
            try:
                if getattr(post, 'url', None):
                    resp = imagekit.cache.invalidation.create(url=post.url)
                    # Optionally, you could store resp.request_id or log it.
            except Exception:
                # don't block deletion on purge failure
                pass

        await session.delete(post)
        await session.commit()

        return {"success": True, "message": "Post deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# text_posts = {
#     1: {"title": "New Post", "content": "Cool test post"},
#     2: {"title": "Python Tip", "content": "Use list comprehensions for cleaner and faster loops."},
#     3: {"title": "Daily Motivation", "content": "Consistency beats intensity every single time."},
#     4: {"title": "FastAPI Insight", "content": "FastAPI automatically generates API docs using Swagger UI."},
#     5: {"title": "Async Magic", "content": "Async endpoints help handle multiple requests efficiently."},
#     6: {"title": "Error Handling", "content": "HTTPException allows clean and meaningful API error responses."},
#     7: {"title": "Backend Basics", "content": "APIs act as a bridge between frontend and database."},
#     8: {"title": "Learning Tip", "content": "Build small projects to understand backend concepts deeply."},
#     9: {"title": "Debugging", "content": "Read error messages carefully—they usually tell you the solution."},
#     10: {"title": "Mini Announcement", "content": "New features coming soon. Stay tuned!"}
# }

# @app.get("/posts")
# def get_all_posts(limit:int):
#     if limit:
#         return list(text_posts.values())[:limit]
#     return text_posts

# @app.get("/posts/{id}")
# def get_post(id:int) -> PostResponse:
#     if id not in text_posts:
#         raise HTTPException(status_code=404, detail ="Post not found")
#     return text_posts.get(id)

# @app.post("/posts")    #post needs schema to define what data it is expecting
# def create_post(post: PostCreate) -> PostResponse:
#     new_post = {"title": post.title, "content": post.content}
#     text_posts[max(text_posts.keys()) + 1] = new_post
#     return new_post

