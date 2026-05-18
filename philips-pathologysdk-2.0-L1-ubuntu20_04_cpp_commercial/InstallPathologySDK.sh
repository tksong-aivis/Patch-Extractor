ls /usr/lib/python3/dist-packages/ | grep apt#!/bin/sh
set -e
ACCEPT=$1
SDK_VERSION="2.0-L1"
agreement() {
echo "By installing this software, you agree to the End User License Agreement for Research Use."
echo "Type 'y' to accept."
read -p "Enter your response:"  ACCEPT_AGREEMENT
}

installSdk() {
echo "Installing PathologySDK"$SDK_VERSION" modules please wait..."
dpkg -i ./pathologysdk-modules/*pixelengine*.deb || true
dpkg -i ./pathologysdk-modules/*eglrendercontext*.deb || true
dpkg -i ./pathologysdk-modules/*gles2renderbackend*.deb || true
dpkg -i ./pathologysdk-modules/*gles3renderbackend*.deb || true
dpkg -i ./pathologysdk-modules/*softwarerenderer*.deb || true

dpkg -i ./pathologysdk-dev-modules/*pixelengine*.deb || true
dpkg -i ./pathologysdk-dev-modules/*eglrendercontext*.deb || true
dpkg -i ./pathologysdk-dev-modules/*gles2renderbackend*.deb || true
dpkg -i ./pathologysdk-dev-modules/*gles3renderbackend*.deb || true
dpkg -i ./pathologysdk-dev-modules/*softwarerenderer*.deb || true

apt-get install -f -y

echo "PathologySDK"$SDK_VERSION" successfully installed"

}

if [ "$ACCEPT" = "-y" ]; then
    echo "Accepted end user license agreement"
	installSdk
	exit 0
elif [ "$ACCEPT" = "" ];then
	agreement
	if [ "$ACCEPT_AGREEMENT" = "y" ]; then
		installSdk
		exit 0
	else
		echo "Exiting installation. Please accept the end user license agreement to install the SDK."
		exit 0
	fi
else
	echo "Exiting installation. Please accept the end user license agreement to install the SDK."
	exit 0
fi
