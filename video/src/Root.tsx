import React from 'react';
import {Composition} from 'remotion';
import {TraduChat, calcMeta, defaultProps} from './TraduChat';

export const Root: React.FC = () => (
	<Composition
		id="TraduChat"
		component={TraduChat}
		width={1920}
		height={1080}
		fps={30}
		durationInFrames={1}
		defaultProps={defaultProps}
		calculateMetadata={calcMeta}
	/>
);
