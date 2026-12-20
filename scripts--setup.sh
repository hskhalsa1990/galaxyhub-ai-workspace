#!/data/data/com.termux/files/usr/bin/bash

echo "======================================="
echo " Galaxy Knowledge Intelligence Hub"
echo "======================================="

pkg update -y
pkg upgrade -o Dpkg::Options::="--force-confold" -y

pkg install -y \
git curl wget python python-pip nodejs \
nano vim openssh clang cmake make \
zip unzip tar tree jq ripgrep fd \
bat eza tmux htop fastfetch rsync

pip install --upgrade pip

mkdir -p ~/Projects
mkdir -p ~/GitHub
mkdir -p ~/KnowledgeHub
mkdir -p ~/AI
mkdir -p ~/Research
mkdir -p ~/Notes
mkdir -p ~/Scripts

echo ""
echo "======================================="
echo " Setup Complete!"
echo "======================================="
fastfetch
