// SPDX-License-Identifier: GPL-2.0-only
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
int main(void)
{
 EGLDisplay d = eglGetDisplay(EGL_DEFAULT_DISPLAY);
 EGLint major, minor, n;
 EGLConfig cfg;
 EGLint spec[] = { EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,
 EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE };
 EGLint pb[] = { EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE };
 EGLint attr[] = { EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE };
 assert(eglInitialize(d,&major,&minor));
 assert(eglChooseConfig(d,spec,&cfg,1,&n) && n==1);
 EGLSurface s=eglCreatePbufferSurface(d,cfg,pb);
 EGLContext c=eglCreateContext(d,cfg,EGL_NO_CONTEXT,attr);
 assert(c!=EGL_NO_CONTEXT && s!=EGL_NO_SURFACE && eglMakeCurrent(d,s,s,c));
 const char *renderer=(const char *)glGetString(GL_RENDERER);
 printf("EGL %d.%d %s %s\n",major,minor,glGetString(GL_VERSION),renderer);
 assert(renderer && (strstr(renderer,"llvmpipe") || strstr(renderer,"softpipe")));
 glClearColor(1,0,1,1);
 glClear(GL_COLOR_BUFFER_BIT);
 unsigned char px[4]={0};
 glReadPixels(7,7,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);
 assert(glGetError()==GL_NO_ERROR && px[0]==255 && px[1]==0 && px[2]==255);
 eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
 eglDestroySurface(d,s); eglDestroyContext(d,c); eglTerminate(d);
 puts("PASS ARM64 software pixel readback");
}
